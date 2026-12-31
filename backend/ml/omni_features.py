"""Season-local feature construction and comparable-player matching."""
from contextlib import closing

import numpy as np
from scipy.spatial.distance import cdist

from data.research import COMPLETE, CURRENT, FIRST, FAMILIES, ZONES, MOVES, load_snapshots, research_connection
from ml.features import MODEL_FEATURES, TARGETS, build_feature_row, feat_to_model_vec, feat_to_sim_vec
from ml.train import load_player_histories

GROUPS = {
    "box": ["gp", "fg_pct", "fg3_pct", "ft_pct", "efg_pct", "pf", "delta_mpg", "delta_ftr"],
    "advanced": ["usage", "ast_pct", "reb_pct", "pace", "def_rating", "off_rating", "pie"],
    "shots": [zone + suffix for zone in ZONES for suffix in ("_share", "_accuracy")] + list(MOVES),
    "creation": ["post_share", "post_ppp", "drives36", "drive_foul_rate"],
    "movement": ["speed_off", "speed_def", "miles_off36", "miles_def36", "def_distance_share"],
    "activity": ["deflections36", "contests36", "loose36"],
}
EXTRA = sum(GROUPS.values(), [])
BASE = len(MODEL_FEATURES)
COLUMNS = MODEL_FEATURES + EXTRA
OUTCOMES = [*TARGETS, "survival"]
COMPONENTS = ["omnicourt", "boosting", "ridge", "comps", "aging"]
VERSION = "omnicourt-v1"


def encode(history, bio, stats):
    row = history[-1]
    feat = build_feature_row(history, bio.get("pos_group") or "W", True, bio)
    base = feat_to_model_vec(feat)
    if history[0]["season"] == FIRST:
        base[[MODEL_FEATURES.index(key) for key in ("experience", "rookie_high_usage")]] = np.nan
        feat["experience"] = 3
    if not bio.get("draft_pick"):
        base[3:6] = np.nan
    for name in ("height_in", "weight_lbs"):
        if not bio.get(name):
            base[MODEL_FEATURES.index(name)] = np.nan
    values = {**row, **stats}
    if len(history) > 1:
        for field in ("mpg", "ftr"):
            values["delta_" + field] = row[field] - history[-2][field]
    for attempt, rate in (("fga", "fg_pct"), ("fg3a", "fg3_pct"), ("fta", "ft_pct")):
        if not row.get(attempt):
            values.pop(rate, None)
    if stats.get("attempts"):
        for zone in ZONES:
            attempts = stats[zone + "_att"]
            values[zone + "_share"] = attempts / stats["attempts"]
            if attempts:
                values[zone + "_accuracy"] = stats[zone + "_made"] / attempts
        for move in MOVES:
            if move in stats:
                values[move] = stats[move] / stats["attempts"]
    distance = stats.get("miles_off36", 0) + stats.get("miles_def36", 0)
    if distance and "miles_def36" in stats and "miles_off36" in stats:
        values["def_distance_share"] = stats["miles_def36"] / distance
    raw = np.array([values.get(name, np.nan) for name in EXTRA], dtype=float)
    samples = np.full(len(EXTRA), float(row["minutes"]) / 12)
    for zone in ZONES:
        samples[EXTRA.index(zone + "_accuracy")] = stats.get(zone + "_att", 0)
    for name in ("post_ppp", "post_share"):
        samples[EXTRA.index(name)] = stats.get("post_plays", 0)
    return base, feat_to_sim_vec(feat), raw, samples / (samples + 24)


def adjust(raw, reliability, norm):
    mean, scale = norm
    return np.clip((raw - mean) / scale, -4, 4) * reliability


def prepare(replay=False):
    with closing(research_connection()) as conn:
        players, histories = load_player_histories(conn)
        ids, snapshots = load_snapshots(conn, histories)
        coverage = {family: [min(years), max(years), len(years)] for family, field in FAMILIES.items()
                    if (years := [year for (_, year), stats in snapshots.items() if field in stats])}
    samples, labels, records = [], {}, []
    for pid, history in histories.items():
        for index, row in enumerate(history):
            year = row["season"]
            if not FIRST <= year <= CURRENT:
                raise ValueError("Season outside research window")
            if year <= COMPLETE and row["gp"] >= 10:
                labels[pid, year] = [row[metric] for metric in TARGETS]
            if row["gp"] < 15 or row["minutes"] < 250:
                continue
            bio = players[pid]
            if replay:
                role = "B" if row["reb36"] >= 9 and row["blk36"] >= 1 else (
                    "G" if row["ast36"] >= 4.5 and row["reb36"] < 8 else "W")
                bio = {"pos_group": role, "draft_pick": bio.get("draft_pick")
                       if bio.get("draft_year") and bio["draft_year"] < year else None}
            samples.append(encode(history[:index + 1], bio, snapshots.get((pid, year), {})))
            records.append((pid, year, row["gp"], row["minutes"], [row[metric] for metric in TARGETS], history[0]["season"]))
    base, sim, raw, reliability = map(np.stack, zip(*samples))
    pids, years, games, minutes, current, entry_year = map(np.array, zip(*records))
    norm, extra = {}, np.empty_like(raw)
    for year in np.unique(years):
        for pos in range(3):
            mask = (years == year) & (base[:, 2] == pos)
            block = raw[mask]
            counts = np.isfinite(block).sum(axis=0)
            mean = np.nansum(block, axis=0) / counts.clip(1)
            scale = np.sqrt(np.nansum((block - mean) ** 2, axis=0) / counts.clip(1))
            scale[(counts < 6) | (scale < 1e-6)] = np.inf
            norm[int(year), pos] = mean, scale
            extra[mask] = adjust(block, reliability[mask], (mean, scale))
    pool = {"pid": pids, "year": years, "age": base[:, 0], "pos": base[:, 2],
            "eligible": (games >= 20) & (minutes >= 350), "sim": sim, "extra": extra,
            "stats": current, "minutes": minutes, "entry_year": entry_year, "norm": norm, "ids": ids, "labels": labels,
            "coverage": coverage}
    return np.column_stack((base, extra)), pool


def outcomes(pool, horizon, cutoff):
    target = np.full((len(pool["pid"]), len(OUTCOMES)), np.nan)
    for index in np.flatnonzero(pool["year"] + horizon <= cutoff):
        future = pool["labels"].get((pool["pid"][index], pool["year"][index] + horizon))
        target[index, -1] = float(future is not None)
        if future is not None:
            target[index, :-1] = future
    return target


def neighbors(pool, indices, cutoff, horizon, query=None):
    candidates = np.flatnonzero(pool["eligible"] & (pool["year"] + horizon <= cutoff))
    queries = pool if query is None else query
    distances = cdist(queries["sim"][indices], pool["sim"][candidates])
    distances += 0.85 * np.abs(queries["age"][indices, None] - pool["age"][candidates])
    distances += 0.9 * (queries["pos"][indices, None] != pool["pos"][candidates])
    for index, distance in zip(indices, distances):
        distance[pool["pid"][candidates] == queries["pid"][index]] = np.inf
        order = np.argpartition(distance, min(160, len(candidates) - 1))[:160] if len(candidates) else []
        shortlist = candidates[order]
        diff = queries["extra"][index] - pool["extra"][shortlist]
        overlap = np.isfinite(diff).sum(axis=1)
        style = np.sqrt(np.nansum(diff ** 2, axis=1) / overlap.clip(1))
        shared = overlap / len(EXTRA)
        score = distance[order] + 1.4 * shared * style + 0.65 * (1 - shared)
        score += 0.4 * (1 - np.minimum(pool["minutes"][shortlist] / 1100, 1))
        matched, seen = [], set()
        for rank in np.argsort(score):
            candidate = shortlist[rank]
            pid = pool["pid"][candidate]
            if pid not in seen and np.isfinite(score[rank]):
                matched.append((candidate, score[rank], int(overlap[rank])))
                seen.add(pid)
                if len(matched) == 25:
                    break
        yield matched


def peer_forecast(matches, target):
    result = np.full(len(OUTCOMES), np.nan)
    if len(matches) >= 4:
        indices, distances, _ = zip(*matches)
        sample = target[list(indices)]
        weights = np.exp(-np.asarray(distances) / 2.3)[:, None] * np.isfinite(sample)
        valid = (weights > 0).sum(axis=0) >= 4
        result[valid] = np.nansum(sample * weights, axis=0)[valid] / weights.sum(axis=0)[valid]
    return result
