"""Inference for versioned research forecasts. No data fetching or fitting at request time."""
from contextlib import closing
from functools import lru_cache

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from data.research import COMPLETE, FIRST, profiles, research_connection
from ml.features import TIER_INFO, TIER_LABELS, TARGETS, build_feature_row
from ml.nba_tiers import blend_development, development_weight, forecast_horizons, tier_summary
from ml.omni_features import (
    COMPONENTS, COLUMNS, EXTRA, GROUPS, OUTCOMES, VERSION, adjust, encode, neighbors, outcomes, peer_forecast,
)
from ml.train_omni import ARTIFACT, DEPTHS, components, depth, forecast

NOTES = {
    "3975": ("2021-12-08", "Stephen Curry discusses confidence in his shot.",
             "斯蒂芬·库里谈自己的投篮信心。",
             "https://www.nba.com/watch/video/stephen-curry-on-shooting-confidence-doing-what-he-loves"),
    "5104157": ("2024-10-21", "Victor Wembanyama discusses applying his offseason improvements in games.",
                "维克托·文班亚马谈如何在比赛中运用休赛期的训练成果。",
                "https://www.nba.com/news/victor-wembanyama-season-no-2-approaches"),
}


@lru_cache(maxsize=1)
def bundle(modified):
    loaded = joblib.load(ARTIFACT)
    if loaded["version"] != VERSION:
        raise ValueError("Incompatible OmniCourt artifact")
    return loaded


def profile_data(pid, history, pool):
    data = profiles(pid, history, pool["ids"].get(pid))
    result = []
    for row in history:
        stats = data.get(row["season"], {})
        entry = {"season": row["season"], "gp": row["gp"], "ftr": row["ftr"] if row.get("fga") else None,
                 "three_par": row["three_par"] if row.get("fga") else None, **stats}
        if pid in NOTES:
            date, english, chinese, link = NOTES[pid]
            if date < f"{row['season']}-07-01":
                entry["note"] = {"date": date, "en": english, "zh": chinese, "url": link}
        result.append(entry)
    return result


def season_label(season):
    return f"{season - 1}-{str(season)[-2:]}"


def comparable_cards(pool, matches, cutoff):
    if not matches:
        return []
    selected = matches[:10]
    ids = [str(pool["pid"][index]) for index, _, _ in selected]
    with closing(research_connection()) as conn:
        people = {row["player_id"]: dict(row) for row in conn.execute(
            "SELECT player_id,full_name,pos_group,headshot_url,draft_pick FROM players WHERE player_id IN ("
            + ",".join("?" for _ in ids) + ")", ids)}
    cards = []
    for pid, (index, distance, overlap) in zip(ids, selected):
        year = int(pool["year"][index])
        trajectory = []
        for offset in range(1, 11):
            future = pool["labels"].get((pid, year + offset))
            if future is not None and year + offset <= cutoff:
                trajectory.append({"year_offset": offset, "season": year + offset,
                                   "age": int(pool["age"][index]) + offset, **dict(zip(TARGETS, future))})
        cards.append({**people[pid], "comp_season": year, "comp_season_label": season_label(year),
                      "comp_age": int(pool["age"][index]), "overlap": overlap, "possible": len(EXTRA),
                      "similarity_pct": round(float(np.exp(-distance / 5.5) * 100), 1),
                      "base_stats": dict(zip(TARGETS, pool["stats"][index].tolist())), "trajectory": trajectory})
    return cards


DRIVERS = [
    ("timeline", "Age & experience", "年龄与经验", ["age", "experience", "rookie_high_usage"]),
    ("frame", "Draft & frame", "选秀与体型", COLUMNS[3:8]),
    ("production", "Production & role", "产出与角色", COLUMNS[9:30] + GROUPS["box"]),
    ("advanced", "Advanced efficiency", "进阶效率", GROUPS["advanced"]),
    ("shot", "Shot mix & creation", "出手分布与创造机会", GROUPS["shots"] + GROUPS["creation"]),
    ("tracking", "Movement & activity", "跑动与防守活动", GROUPS["movement"] + GROUPS["activity"]),
]


def driver_batch(vector, baseline, include):
    rows, groups = [vector], []
    if include:
        for key, english, chinese, names in DRIVERS:
            indices = [COLUMNS.index(name) for name in names if np.isfinite(vector[COLUMNS.index(name)])]
            if indices:
                modified = vector.copy()
                modified[indices] = baseline[indices]
                rows.append(modified)
                groups.append({"key": key, "label_en": english, "label_zh": chinese})
    return np.stack(rows), groups


def predict(history, bio, pid, name, mode, include_drivers, artifact, profile, tier=None):
    from ml.predictor import _generate_scouting_report

    pool = artifact["pool"]
    row = history[-1]
    age_share = development_weight(tier, row) if mode == "adaptive" else 0.0
    year, age = int(row["season"]), int(row["age"])
    cutoff = min(year, COMPLETE)
    pos = bio.get("pos_group") or "W"
    base, sim, raw, reliability = encode(history, bio, profile[-1])
    normalized = adjust(raw, reliability, pool["norm"][year, int(base[2])])
    query = {"pid": np.array([pid or "custom"]), "sim": sim[None], "age": np.array([age]),
             "pos": base[2:3], "extra": normalized[None]}
    matrix, drivers = driver_batch(np.r_[base, normalized], artifact["baseline"], include_drivers)
    levels = np.full(len(matrix), depth(matrix[:1])[0])
    current = np.tile([row[key] for key in TARGETS], (len(matrix), 1))
    trajectory, contributions, comps = [], [], []
    peaks = np.full(len(matrix), -np.inf)
    pool_size = 0
    with threadpool_limits(limits=1):
        for horizon in forecast_horizons(age):
            matches = next(neighbors(pool, [0], cutoff, horizon, query))
            if horizon == 1:
                comps = comparable_cards(pool, matches, cutoff)
                pool_size = len(matches)
            peers = peer_forecast(matches, peer_targets(ARTIFACT.stat().st_mtime_ns, horizon))
            predictions = components(artifact["models"][horizon], matrix, current, np.tile(peers, (len(matrix), 1)))
            calibration = artifact["calibration"][horizon]
            bands, weights = forecast(predictions, calibration, levels, mode)
            if age_share:
                age_bands, age_weights = forecast(predictions, calibration, levels, "aging")
                blend_development(bands, age_bands, age_share)
                blend_development(weights, age_weights, age_share)
            peaks = np.maximum(peaks, bands[:, 0, 1])
            metrics = {}
            contribution = {}
            for index, metric in enumerate(OUTCOMES):
                calibration_row = calibration[metric][levels[0]]
                contribution[metric] = {"weights": dict(zip(COMPONENTS, weights[0, index].tolist())),
                                        "n": calibration_row["n"], "pool_n": calibration_row["pool_n"]}
                if metric in TARGETS:
                    values = np.round(bands[0, index], 4 if metric == "ts_pct" else 2).tolist()
                    metrics[metric] = dict(zip(("floor", "median", "ceiling"), values))
            contributions.append(contribution)
            trajectory.append({"season": year + horizon, "season_label": season_label(year + horizon),
                               "age": age + horizon, "is_projected": True, "metrics": metrics,
                               "survival_rate": round(float(bands[0, -1, 1]) * 100, 1)})
        probs = dict(zip(artifact["tiers"].classes_, artifact["tiers"].predict_proba(matrix[:1])[0]))
    tiers = [{"tier": label, "label_en": TIER_INFO[label]["en"], "label_zh": TIER_INFO[label]["zh"],
              "color": TIER_INFO[label]["color"], "probability": round(float(probs.get(label, 0)) * 100, 1)}
             for label in reversed(TIER_LABELS)]
    if not trajectory:
        peaks.fill(row["impact_score"])
        drivers = []
    peak = round(float(peaks[0]), 2)
    for driver, value in zip(drivers, peaks[1:]):
        delta = round(float(peaks[0] - value), 2)
        driver.update(delta=delta, direction="pos" if delta >= 0 else "neg")
    history_points = [{"season": item["season"], "season_label": season_label(item["season"]),
                       "age": int(item["age"]), "is_projected": False, "survival_rate": 100.0,
                       "metrics": {metric: dict.fromkeys(("floor", "median", "ceiling"), item[metric])
                                   for metric in TARGETS}} for item in history[-5:]]
    peer_weight = contributions[0]["impact_score"]["weights"]["comps"] if contributions else 0.0
    age_weight = contributions[0]["impact_score"]["weights"]["aging"] if tier and contributions else 0.0
    return {"player_name": name, "pos_group": pos, "current_age": age, "current_season": year,
            **tier_summary(tier, age_share, trajectory),
            "peak_impact_projected": peak, "history": history_points, "projection": trajectory,
            "tier_probabilities": tiers, "projection_drivers": drivers, "comps": comps,
            "scouting_report": _generate_scouting_report(build_feature_row(history, pos, True, bio), pos, tiers, peak, name),
            "model_blend": {"ml_weight": max(0.0, 1 - peer_weight - age_weight), "comp_weight": peer_weight,
                            **({"aging_weight": age_weight} if tier else {}), "comp_pool_size": pool_size},
            "forecast_model": mode, "version": VERSION, "training_end": COMPLETE, "profiles": profile,
            "contributions": contributions, "depth": DEPTHS[levels[0]], "left_censored": history[0]["season"] == FIRST}


@lru_cache(maxsize=10)
def peer_targets(modified, horizon):
    return outcomes(bundle(modified)["pool"], horizon, COMPLETE)
