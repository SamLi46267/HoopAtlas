"""Hybrid 3-Layer Prediction Engine: Draft-Aware ML + CARMELO Comps + Drivers + What-If Simulator."""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.research import research_connection
from ml.nba_tiers import DEVELOPMENT_METRICS, MAX_FORECAST_AGE, adjust_rim_protection, career_tier, development_weight, forecast_horizons, tier_summary
from ml.omnicourt import ARTIFACT, bundle as omni_bundle, predict as predict_omni, profile_data
from ml.features import (
    MODEL_FEATURES,
    TARGETS,
    TIER_INFO,
    TIER_LABELS,
    build_feature_row,
    feat_to_model_vec,
    feat_to_sim_vec,
)

MODELS_DIR = ROOT / "data" / "models"
BUNDLE_PATH = MODELS_DIR / "projection_bundle.joblib"

_BUNDLE_CACHE: Optional[dict] = None


def get_bundle(force_reload: bool = False) -> dict:
    global _BUNDLE_CACHE
    if _BUNDLE_CACHE is None or force_reload:
        if not BUNDLE_PATH.exists():
            raise FileNotFoundError(
                f"Trained model bundle not found at {BUNDLE_PATH}. Run backend/ml/train.py first."
            )
        _BUNDLE_CACHE = joblib.load(BUNDLE_PATH)
    return _BUNDLE_CACHE


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    if len(values) == 0:
        return 0.0
    if len(values) == 1:
        return float(values[0])
    sorter = np.argsort(values)
    values = values[sorter]
    weights = weights[sorter]
    cum = np.cumsum(weights) / np.sum(weights)
    return float(np.interp(q, cum, values))


def _clamp_stat(stat: str, val: float) -> float:
    bounds = {
        "impact_score": (-5.5, 11.5),
        "ppg": (0.5, 38.0),
        "rpg": (0.5, 16.5),
        "apg": (0.2, 13.5),
        "spg": (0.1, 3.0),
        "bpg": (0.0, 4.5),
        "ts_pct": (0.40, 0.75),
        "mpg": (8.0, 40.5),
    }
    lo, hi = bounds.get(stat, (-10.0, 50.0))
    return _clamp(val, lo, hi)


def _predict_ml_peak_impact(X: np.ndarray, bundle: dict) -> float:
    vals = []
    for h in (2, 3, 4):
        m = bundle["regressors"][h]["impact_score"]
        v = 0.65 * float(m["hgbr"].predict(X)[0]) + 0.35 * float(m["ridge"].predict(X)[0])
        vals.append(v)
    return max(vals)


def compute_projection_drivers(X: np.ndarray, bundle: dict, horizons=(2, 3, 4)) -> List[dict]:
    """Fast batched counterfactual group ablation showing WHY the model produced this peak forecast."""
    baseline = bundle.get("baseline_feat")
    if baseline is None or len(baseline) != X.shape[1]:
        return []

    feat_idx = {f: i for i, f in enumerate(MODEL_FEATURES)}
    groups = [
        ("age_curve", "Age & Development Runway", "年龄与成长窗口", ["age", "experience"]),
        ("draft_pedigree", "Draft Capital & Frame", "选秀顺位与静态天赋", ["draft_pick_log", "is_lottery", "is_top5_pick", "height_in", "weight_lbs"]),
        ("scoring_role", "Scoring Volume & Minutes", "得分产量与核心角色", ["ppg", "pts36", "z_pts36", "usg_proxy", "z_usg", "mpg", "minutes", "rookie_high_usage"]),
        ("efficiency", "Shooting Efficiency (TS%)", "投射与真实命中率", ["ts_pct", "rts_pct", "z_rts", "three_par", "z_three_par", "ftr", "z_ftr"]),
        ("playmaking", "Playmaking & Ball Control", "组织视野与失误控制", ["apg", "ast36", "z_ast36", "ast_tov", "tov", "tov36", "z_tov36"]),
        ("defense_glass", "Defense & Rebounding", "防守破坏力与篮板", ["rpg", "reb36", "z_reb36", "spg", "stl36", "z_stl36", "bpg", "blk36", "z_blk36"]),
    ]

    # Stack [base, cf_0, cf_1, ..., cf_5] into ONE 7-row batch for 7x faster inference
    batch = np.repeat(X, len(groups) + 1, axis=0)
    for row_i, (_, _, _, cols) in enumerate(groups, start=1):
        for c in cols:
            if c in feat_idx:
                batch[row_i, feat_idx[c]] = baseline[feat_idx[c]]

    preds_per_h = []
    for h in horizons:
        m = bundle["regressors"][h]["impact_score"]
        p = 0.65 * m["hgbr"].predict(batch) + 0.35 * m["ridge"].predict(batch)
        preds_per_h.append(p)
    peaks = np.max(np.vstack(preds_per_h), axis=0)
    base_peak = float(peaks[0])

    drivers = []
    for i, (key, en, zh, _) in enumerate(groups, start=1):
        delta = round(base_peak - float(peaks[i]), 2)
        drivers.append(
            {
                "key": key,
                "label_en": en,
                "label_zh": zh,
                "delta": delta,
                "direction": "pos" if delta >= 0 else "neg",
            }
        )

    drivers.sort(key=lambda d: abs(d["delta"]), reverse=True)
    return drivers


def _find_similarity_comps(
    sim_vec: np.ndarray,
    age: int,
    pos_group: str,
    exclude_player_id: Optional[str],
    bundle: dict,
    top_k: int = 25,
) -> List[dict]:
    entries = bundle["sim_index"]["entries"]
    mat = bundle["sim_index"]["matrix"]

    diff = mat - sim_vec[None, :]
    dists = np.sqrt(np.sum(diff * diff, axis=1))

    ages = np.array([e["age"] for e in entries], dtype=float)
    age_diff = np.abs(ages - float(age))
    same_pos = np.array([1.0 if e["pos_group"] == pos_group else 0.0 for e in entries], dtype=float)

    adj_dists = dists + age_diff * 0.85 + (1.0 - same_pos) * 0.90

    order = np.argsort(adj_dists)
    seen = set()
    if exclude_player_id:
        seen.add(exclude_player_id)

    comps = []
    for idx in order:
        e = entries[int(idx)]
        pid = e["player_id"]
        if pid in seen:
            continue
        seen.add(pid)
        d = float(adj_dists[int(idx)])
        sim_pct = round(_clamp(100.0 * math.exp(-d / 5.5), 35.0, 99.0), 1)
        weight = math.exp(-d / 2.3)
        comps.append(
            {
                "player_id": pid,
                "full_name": e["full_name"],
                "pos_group": e["pos_group"],
                "headshot_url": e["headshot_url"],
                "draft_pick": e.get("draft_pick"),
                "comp_season": e["season"],
                "comp_season_label": f"{e['season'] - 1}-{str(e['season'])[-2:]}",
                "comp_age": e["age"],
                "similarity_pct": sim_pct,
                "weight": weight,
                "base_stats": {
                    "impact_score": e["impact_score"],
                    "ppg": e["ppg"],
                    "rpg": e["rpg"],
                    "apg": e["apg"],
                    "spg": e["spg"],
                    "bpg": e["bpg"],
                    "ts_pct": e["ts_pct"],
                    "mpg": e["mpg"],
                },
                "future": e["future"],
            }
        )
        if len(comps) >= top_k:
            break
    return comps


def _generate_scouting_report(
    feat: Dict[str, float],
    pos_group: str,
    tier_probs: List[dict],
    peak_impact: float,
    player_name: str,
) -> dict:
    strengths_en, strengths_zh = [], []
    swings_en, swings_zh = [], []

    if feat.get("is_top5_pick", 0.0) >= 0.5 and feat["age"] <= 21:
        strengths_en.append("Elite top-5 draft pedigree with steep young-star development curve")
        strengths_zh.append("顶级前五顺位天赋背书，年轻成长曲线斜率陡峭")
    if feat["z_pts36"] >= 0.7 or feat["ppg"] >= 17.0:
        strengths_en.append("High-volume scoring gravity for age/role")
        strengths_zh.append("同龄/同位置顶级得分产量与进攻牵制力")
    if feat["z_rts"] >= 0.45 or feat["ts_pct"] >= 0.60:
        strengths_en.append("Above-league scoring efficiency (TS%)")
        strengths_zh.append("高于联盟平均的真实命中率与终结效率")
    if feat["z_ast36"] >= 0.7:
        strengths_en.append("Advanced playmaking & creation vision")
        strengths_zh.append("出色的组织传导与阅读防守视野")
    if feat["z_stl36"] >= 0.7:
        strengths_en.append("Disruptive perimeter instincts & ball-hawking")
        strengths_zh.append("极具侵略性的外线抢断与防传球路线嗅觉")
    if feat["z_blk36"] >= 0.8:
        strengths_en.append("Impactful rim protection & shot-altering length")
        strengths_zh.append("具备改变进攻选择的禁区护框与封盖能力")
    if feat["z_reb36"] >= 0.8:
        strengths_en.append("Strong rebounding motor & glass control")
        strengths_zh.append("强悍的篮板保护与内线卡位积极性")
    if feat["z_ftr"] >= 0.6:
        strengths_en.append("Consistent rim pressure & foul-drawing ability")
        strengths_zh.append("持续制造杀伤与博取罚球的能力")
    if feat["age"] <= 20:
        strengths_en.append("Long developmental runway (age 19–20 upside curve)")
        strengths_zh.append("极其年轻的年龄曲线，拥有巨大成长上限")

    if feat["z_rts"] < -0.2:
        swings_en.append("Shooting efficiency & shot selection discipline")
        swings_zh.append("提升投篮选择与真实命中率（TS%）")
    if feat["three_par"] < 0.28 and pos_group in ("G", "W"):
        swings_en.append("Expanding 3-point volume & perimeter gravity")
        swings_zh.append("扩大三分出手比重与外线空间牵制")
    if feat["z_tov36"] > 0.6:
        swings_en.append("Live-ball turnover control under tighter coverage")
        swings_zh.append("在高压防守下控制失误率与决策稳定性")
    if feat["z_ast36"] < 0.0 and pos_group in ("G", "W"):
        swings_en.append("Secondary playmaking & processing speed vs. help")
        swings_zh.append("强化面对协防时的二次组织与出球速度")
    if feat["z_stl36"] < -0.2 and feat["z_blk36"] < 0.0:
        swings_en.append("Consistent defensive event creation & off-ball focus")
        swings_zh.append("提高防守端存在感与无球协防轮转专注度")

    fallback_strengths = [
        ("Adaptable team fit with scalable minutes", "良好的团队适配性与可扩展的出场时间"),
        ("Balanced role versatility across lineups", "跨阵容的均衡角色适配与功能性"),
        ("Reliable positional foundation for growth", "具备扎实的同位置成长基础模板"),
    ]
    for fe, fz in fallback_strengths:
        if len(strengths_en) >= 3:
            break
        if fe not in strengths_en:
            strengths_en.append(fe)
            strengths_zh.append(fz)

    fallback_swings = [
        ("Sustaining two-way impact across playoff-style matchups", "在高强度季后赛对抗中维持攻防两端影响力"),
        ("Consistency in decision-making under late-clock pressure", "在关键时刻与高压防守下保持决策稳定性"),
    ]
    for fe, fz in fallback_swings:
        if len(swings_en) >= 2:
            break
        if fe not in swings_en:
            swings_en.append(fe)
            swings_zh.append(fz)

    top_tier = max(tier_probs, key=lambda x: x["probability"])
    age = int(round(feat["age"]))
    if age >= MAX_FORECAST_AGE:
        summary_en = f"No future NBA seasons projected beyond age {MAX_FORECAST_AGE}."
        summary_zh = f"不预测 {MAX_FORECAST_AGE} 岁之后的 NBA 赛季。"
    elif peak_impact >= 6.0:
        summary_en = (
            f"At age {age}, {player_name} projects on a franchise-cornerstone trajectory "
            f"(peak Impact {peak_impact:+.1f}). Most likely outcome: {top_tier['label_en']} ({top_tier['probability']:.0f}%)."
        )
        summary_zh = (
            f"在 {age} 岁的节点上，{player_name} 的发展模型指向建队基石级别轨迹"
            f"（巅峰影响力 {peak_impact:+.1f}）。最可能层级：{top_tier['label_zh']}（{top_tier['probability']:.0f}%）。"
        )
    elif peak_impact >= 3.6:
        summary_en = (
            f"At age {age}, {player_name} carries strong All-Star upside "
            f"(projected peak Impact {peak_impact:+.1f}) with a primary outlook of {top_tier['label_en']} ({top_tier['probability']:.0f}%)."
        )
        summary_zh = (
            f"在 {age} 岁的节点上，{player_name} 展现出全明星级上限"
            f"（预计巅峰影响力 {peak_impact:+.1f}），核心前景为 {top_tier['label_zh']}（{top_tier['probability']:.0f}%）。"
        )
    else:
        summary_en = (
            f"At age {age}, {player_name} projects as a {top_tier['label_en']} "
            f"(peak Impact {peak_impact:+.1f}), with upside tied to hitting key development swing skills."
        )
        summary_zh = (
            f"在 {age} 岁的节点上，{player_name} 预计成长为 {top_tier['label_zh']}"
            f"（巅峰影响力 {peak_impact:+.1f}），上限高度取决于关键进化项的兑现。"
        )

    return {
        "strengths_en": strengths_en[:3],
        "strengths_zh": strengths_zh[:3],
        "swing_skills_en": swings_en[:2],
        "swing_skills_zh": swings_zh[:2],
        "summary_en": summary_en,
        "summary_zh": summary_zh,
    }


def predict_career(
    history: List[Dict[str, Any]],
    pos_group: str,
    player_name: str,
    exclude_player_id: Optional[str] = None,
    apply_rookie_shrinkage: bool = True,
    comp_blend_weight: float = 0.40,
    age_override: Optional[int] = None,
    base_season: Optional[int] = None,
    bio: Optional[Dict[str, Any]] = None,
    include_drivers: bool = True,
    model: str = "legacy",
    observed_tier: Optional[dict] = None,
    observed_history: Optional[List[Dict[str, Any]]] = None,
) -> dict:
    """Run draft-aware hybrid projection for up to 10 seasons, through age 45."""
    artifact = omni_bundle(ARTIFACT.stat().st_mtime_ns) if ARTIFACT.is_file() else None
    profile = profile_data(exclude_player_id, history, artifact["pool"]) if artifact else []
    tier = (observed_tier or career_tier(history, bio or {})) if exclude_player_id is not None else None
    observed = observed_history or history
    block_delta = history[-1]["bpg"] - observed[-1]["bpg"]
    if model != "legacy" and artifact:
        result = predict_omni(history, {**(bio or {}), "pos_group": pos_group}, exclude_player_id,
                            player_name, model, include_drivers, artifact, profile, tier)
        return adjust_rim_protection(result, observed, block_delta)
    if history[-1]["season"] >= 2001:
        history = [row for row in history if row["season"] >= 2001]
    bundle = get_bundle()
    feat = build_feature_row(
        history,
        pos_group=pos_group,
        apply_rookie_shrinkage=apply_rookie_shrinkage,
        bio=bio,
    )
    latest = history[-1]
    cur_season = int(base_season or latest.get("season") or 2027)
    cur_age = int(age_override if age_override is not None else round(feat["age"]))
    feat["age"] = float(cur_age)

    X = feat_to_model_vec(feat).reshape(1, -1)
    sim_vec = feat_to_sim_vec(feat)

    # Layer 1: ML Ensemble (+1..+5 direct, +6..+10 via aging curves)
    ml_preds: Dict[int, Dict[str, float]] = {}
    for h in range(1, 6):
        ml_preds[h] = {}
        for t in TARGETS:
            m = bundle["regressors"][h][t]
            val = 0.65 * float(m["hgbr"].predict(X)[0]) + 0.35 * float(m["ridge"].predict(X)[0])
            ml_preds[h][t] = _clamp_stat(t, val)

    aging = bundle["aging_curves"].get(pos_group, bundle["aging_curves"]["ALL"])
    for h in range(6, 11):
        prev = ml_preds[h - 1]
        a_key = str(int(_clamp(cur_age + h - 1, 19, 38)))
        ml_preds[h] = {}
        for t in TARGETS:
            delta = float(aging.get(a_key, {}).get(t, 0.0))
            ml_preds[h][t] = _clamp_stat(t, prev[t] + delta)

    # Layer 2: CARMELO Similarity Comps (draft-aware for young players)
    comps = _find_similarity_comps(sim_vec, cur_age, pos_group, exclude_player_id, bundle, top_k=25)

    # Historical anchors
    hist_points = []
    for s in history[-5:]:
        yr = int(s["season"])
        hist_points.append(
            {
                "season": yr,
                "season_label": f"{yr - 1}-{str(yr)[-2:]}",
                "age": int(s["age"]),
                "is_projected": False,
                "survival_rate": 100.0,
                "metrics": {
                    t: {
                        "floor": round(float(s[t]), 4 if t == "ts_pct" else 2),
                        "median": round(float(s[t]), 4 if t == "ts_pct" else 2),
                        "ceiling": round(float(s[t]), 4 if t == "ts_pct" else 2),
                    }
                    for t in TARGETS
                },
            }
        )

    trajectory: List[dict] = []
    peak_impact = -math.inf
    age_share = development_weight(tier, latest)
    age_path = {metric: latest[metric] for metric in DEVELOPMENT_METRICS}
    first_peer_share = comp_blend_weight
    for h in forecast_horizons(cur_age):
        proj_yr = cur_season + h
        proj_age = cur_age + h
        metrics_h: Dict[str, dict] = {}

        known_survival, known_sw = [], []
        for c in comps:
            f = c["future"][h - 1]
            if f is None:
                continue
            known_survival.append(0.0 if f.get("dropped") else 1.0)
            known_sw.append(c["weight"])
        survival = (
            float(np.sum(np.array(known_survival) * np.array(known_sw)) / np.sum(known_sw)) * 100.0
            if known_sw
            else max(15.0, 95.0 - h * 7.5)
        )

        w_comp = comp_blend_weight * min(1.0, len(known_sw) / 10.0)
        w_ml = 1.0 - w_comp

        for t in TARGETS:
            ml_val = ml_preds[h][t]
            vals, ws = [], []
            for c in comps:
                f = c["future"][h - 1]
                if f is not None and not f.get("dropped") and t in f:
                    vals.append(float(f[t]))
                    ws.append(c["weight"])

            if len(vals) >= 4:
                va = np.array(vals, dtype=float)
                wa = np.array(ws, dtype=float)
                comp_med = _weighted_quantile(va, wa, 0.50)
                comp_p10 = _weighted_quantile(va, wa, 0.12)
                comp_p90 = _weighted_quantile(va, wa, 0.88)
                blended_med = w_ml * ml_val + w_comp * comp_med
                spread_lo = max(0.02 if t == "ts_pct" else 0.35, comp_med - comp_p10)
                spread_hi = max(0.02 if t == "ts_pct" else 0.45, comp_p90 - comp_med)
            else:
                blended_med = ml_val
                base_sd = {"impact_score": 1.6, "ppg": 3.5, "rpg": 1.6, "apg": 1.3, "spg": 0.35, "bpg": 0.35, "ts_pct": 0.035, "mpg": 4.5}[t]
                spread_lo = base_sd * math.sqrt(h / 2.5)
                spread_hi = base_sd * math.sqrt(h / 2.5) * 1.15

            if tier and h == 1 and t == "impact_score":
                first_peer_share = w_comp if len(vals) >= 4 else 0.0
            if age_share and t in age_path:
                age_key = str(int(_clamp(proj_age - 1, 19, 38)))
                age_path[t] = _clamp_stat(t, age_path[t] + aging.get(age_key, {}).get(t, 0.0))
                blended_med = (1 - age_share) * blended_med + age_share * age_path[t]
            med = _clamp_stat(t, blended_med)
            flr = _clamp_stat(t, min(med, med - spread_lo))
            ceil = _clamp_stat(t, max(med, med + spread_hi))

            dec = 4 if t == "ts_pct" else 2
            metrics_h[t] = {
                "floor": round(flr, dec),
                "median": round(med, dec),
                "ceiling": round(ceil, dec),
            }

        peak_impact = max(peak_impact, metrics_h["impact_score"]["median"])
        trajectory.append(
            {
                "season": proj_yr,
                "season_label": f"{proj_yr - 1}-{str(proj_yr)[-2:]}",
                "age": proj_age,
                "is_projected": True,
                "survival_rate": round(survival, 1),
                "metrics": metrics_h,
            }
        )

    # Calibrated 5-year Career Peak Tier probabilities
    probs = bundle["tier_classifier"].predict_proba(X)[0]
    classes = list(bundle["tier_classifier"].classes_)
    raw_probs = {label: 0.0 for label in TIER_LABELS}
    for cls_idx, p in zip(classes, probs):
        raw_probs[TIER_LABELS[int(cls_idx)]] = float(p)

    total_p = sum(raw_probs.values()) or 1.0
    tier_probs = []
    running = 0.0
    ordered_labels = list(reversed(TIER_LABELS))
    for i, label in enumerate(ordered_labels):
        if i == len(ordered_labels) - 1:
            pct = round(max(0.0, 100.0 - running), 1)
        else:
            pct = round(raw_probs[label] / total_p * 100.0, 1)
            running += pct
        info = TIER_INFO[label]
        tier_probs.append(
            {
                "tier": label,
                "label_en": info["en"],
                "label_zh": info["zh"],
                "color": info["color"],
                "probability": pct,
            }
        )

    top_comps = []
    for c in comps[:10]:
        traj = []
        for idx, f in enumerate(c["future"]):
            if f is None or f.get("dropped"):
                continue
            traj.append({"year_offset": idx + 1, **f})
        top_comps.append(
            {
                "player_id": c["player_id"],
                "full_name": c["full_name"],
                "pos_group": c["pos_group"],
                "headshot_url": c["headshot_url"],
                "draft_pick": c.get("draft_pick"),
                "comp_season": c["comp_season"],
                "comp_season_label": c["comp_season_label"],
                "comp_age": c["comp_age"],
                "similarity_pct": c["similarity_pct"],
                "base_stats": c["base_stats"],
                "trajectory": traj,
            }
        )

    if not trajectory:
        peak_impact = float(latest["impact_score"])
    driver_horizons = tuple(h for h in (2, 3, 4) if h <= len(trajectory)) or (1,)
    drivers = compute_projection_drivers(X, bundle, driver_horizons) if include_drivers and trajectory else []
    scouting = _generate_scouting_report(feat, pos_group, tier_probs, peak_impact, player_name)

    result = {
        "player_name": player_name,
        "profiles": profile,
        "forecast_model": "legacy",
        **tier_summary(tier, age_share, trajectory),
        "fallback": model != "legacy",
        "pos_group": pos_group,
        "current_age": cur_age,
        "current_season": cur_season,
        "peak_impact_projected": round(peak_impact, 2),
        "history": hist_points,
        "projection": trajectory,
        "tier_probabilities": tier_probs,
        "projection_drivers": drivers,
        "comps": top_comps,
        "scouting_report": scouting,
        "model_blend": {
            "ml_weight": round((1.0 - first_peer_share) * (1 - age_share), 6),
            "comp_weight": round(first_peer_share * (1 - age_share), 6),
            **({"aging_weight": age_share} if tier else {}),
            "comp_pool_size": len(comps),
        },
    }
    return adjust_rim_protection(result, observed, block_delta)


def predict_what_if(
    history: List[Dict[str, Any]],
    pos_group: str,
    player_name: str,
    adjustments: Dict[str, float],
    exclude_player_id: Optional[str] = None,
    bio: Optional[Dict[str, Any]] = None,
    model: str = "legacy",
) -> dict:
    """Apply counterfactual development levers to a player's latest season and re-project."""
    if not any(adjustments.values()):
        return predict_career(history, pos_group, player_name, exclude_player_id, bio=bio, model=model,
                              apply_rookie_shrinkage=len(history) <= 2 or history[-1]["minutes"] < 1100)
    observed_tier = career_tier(history, bio or {}) if exclude_player_id is not None else None
    if model == "legacy" and history[-1]["season"] >= 2001:
        history = [row for row in history if row["season"] >= 2001]
    mod_history = copy.deepcopy(history)
    latest = mod_history[-1]

    d_fg3 = float(adjustments.get("delta_fg3_pct", 0.0))  # percentage points, e.g. +8.0
    d_ts = float(adjustments.get("delta_ts_pct", 0.0))    # percentage points, e.g. +5.0
    d_apg = float(adjustments.get("delta_apg", 0.0))
    d_tov = float(adjustments.get("delta_tov", 0.0))
    d_stocks = float(adjustments.get("delta_stocks", 0.0))
    d_mpg = float(adjustments.get("delta_mpg", 0.0))

    # Fetch latest season baseline to keep z-scores mathematically consistent
    conn = research_connection()
    try:
        brow = conn.execute(
            "SELECT * FROM season_baselines WHERE season = ? LIMIT 1",
            (int(latest["season"]),),
        ).fetchone()
        if not brow:
            brow = conn.execute("SELECT * FROM season_baselines ORDER BY season DESC LIMIT 1").fetchone()
        base = dict(brow) if brow else {}
    finally:
        conn.close()

    # Translate 3P% improvement into TS% & PPG lift cleanly
    fg3a = float(latest.get("fg3a", 3.5))
    extra_pts_from_3 = max(0.0, fg3a) * (d_fg3 / 100.0) * 3.0
    ts_lift = (d_ts / 100.0) + (d_fg3 / 100.0) * 0.25 * float(latest.get("three_par", 0.30))

    new_mpg = _clamp(float(latest["mpg"]) + d_mpg, 10.0, 40.0)
    new_ts = _clamp(float(latest["ts_pct"]) + ts_lift, 0.38, 0.74)
    # Efficiency boost also lifts PPG on similar shot volume
    ts_pts_lift = (new_ts - float(latest["ts_pct"])) * 2.0 * (float(latest.get("fga", 12.0)) + 0.44 * float(latest.get("fta", 3.5)))
    new_ppg = _clamp(float(latest["ppg"]) + max(extra_pts_from_3, ts_pts_lift) + d_mpg * 0.35, 1.0, 38.0)
    new_apg = _clamp(float(latest["apg"]) + d_apg, 0.2, 14.0)
    new_tov = _clamp(float(latest["tov"]) + d_tov, 0.3, 6.5)
    new_spg = _clamp(float(latest["spg"]) + d_stocks * 0.55, 0.1, 3.2)
    new_bpg = _clamp(float(latest["bpg"]) + d_stocks * 0.45 + adjustments.get("delta_bpg", 0.0), 0.0, 6.0)
    new_rpg = _clamp(float(latest["rpg"]) + d_mpg * 0.12, 0.5, 16.5)

    scale36 = 36.0 / max(new_mpg, 6.0)
    latest["mpg"] = round(new_mpg, 2)
    latest["ppg"] = round(new_ppg, 2)
    latest["rpg"] = round(new_rpg, 2)
    latest["apg"] = round(new_apg, 2)
    latest["spg"] = round(new_spg, 2)
    latest["bpg"] = round(new_bpg, 2)
    latest["tov"] = round(new_tov, 2)
    latest["ts_pct"] = round(new_ts, 4)
    latest["ast_tov"] = round(new_apg / max(new_tov, 0.35), 3)
    latest["pts36"] = round(new_ppg * scale36, 2)
    latest["reb36"] = round(new_rpg * scale36, 2)
    latest["ast36"] = round(new_apg * scale36, 2)
    latest["stl36"] = round(new_spg * scale36, 2)
    latest["blk36"] = round(new_bpg * scale36, 2)
    latest["tov36"] = round(new_tov * scale36, 2)

    if base:
        rts = new_ts - base["avg_ts"]
        latest["rts_pct"] = round(rts, 4)
        latest["z_pts36"] = round(_clamp((latest["pts36"] - base["avg_pts36"]) / base["std_pts36"], -3.5, 4.0), 3)
        latest["z_reb36"] = round(_clamp((latest["reb36"] - base["avg_reb36"]) / base["std_reb36"], -3.5, 4.0), 3)
        latest["z_ast36"] = round(_clamp((latest["ast36"] - base["avg_ast36"]) / base["std_ast36"], -3.5, 4.0), 3)
        latest["z_stl36"] = round(_clamp((latest["stl36"] - base["avg_stl36"]) / base["std_stl36"], -3.5, 4.0), 3)
        latest["z_blk36"] = round(_clamp((latest["blk36"] - base["avg_blk36"]) / base["std_blk36"], -3.5, 4.0), 3)
        latest["z_tov36"] = round(_clamp((latest["tov36"] - base["avg_tov36"]) / base["std_tov36"], -3.5, 4.0), 3)
        latest["z_rts"] = round(_clamp(rts / base["std_ts"], -3.5, 4.0), 3)
        raw_imp = (
            1.65 * latest["z_pts36"]
            + 1.15 * latest["z_rts"]
            + 1.05 * latest["z_ast36"]
            + 0.65 * latest["z_reb36"]
            + 0.72 * latest["z_stl36"]
            + 0.58 * latest["z_blk36"]
            - 0.75 * latest["z_tov36"]
            + 0.14 * (new_mpg - 22.0)
        )
        latest["impact_score"] = round(_clamp(raw_imp, -6.5, 11.5), 3)

    apply_shrink = len(mod_history) <= 2 or float(latest.get("minutes", 0)) < 1200
    return predict_career(
        history=mod_history,
        pos_group=pos_group,
        player_name=player_name,
        exclude_player_id=exclude_player_id,
        apply_rookie_shrinkage=apply_shrink,
        comp_blend_weight=0.32,  # lean slightly more toward ML so What-If sliders respond smoothly
        observed_tier=observed_tier,
        observed_history=history,
        bio=bio,
        model=model,
    )
