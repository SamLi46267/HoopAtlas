"""Shared feature engineering for DARKO-style recency blending, draft pedigree, and rookie shrinkage."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np

POS_MAP = {"G": 0, "W": 1, "B": 2}
DEFAULT_HEIGHT = {"G": 75.0, "W": 79.0, "B": 83.0}
DEFAULT_WEIGHT = {"G": 195.0, "W": 218.0, "B": 245.0}

MODEL_FEATURES = [
    "age",
    "experience",
    "pos_id",
    "draft_pick_log",
    "is_lottery",
    "is_top5_pick",
    "height_in",
    "weight_lbs",
    "rookie_high_usage",
    "mpg",
    "minutes",
    "ppg",
    "rpg",
    "apg",
    "spg",
    "bpg",
    "tov",
    "ts_pct",
    "rts_pct",
    "three_par",
    "ftr",
    "ast_tov",
    "pts36",
    "reb36",
    "ast36",
    "stl36",
    "blk36",
    "tov36",
    "usg_proxy",
    "impact_score",
    "z_pts36",
    "z_reb36",
    "z_ast36",
    "z_stl36",
    "z_blk36",
    "z_tov36",
    "z_rts",
    "z_three_par",
    "z_ftr",
    "z_usg",
    "delta_impact",
    "delta_pts36",
    "delta_rts",
]

FEATURE_LABELS = {
    "age": {"en": "Age Curve", "zh": "年龄曲线"},
    "experience": {"en": "NBA Experience", "zh": "联盟经验"},
    "draft_pick_log": {"en": "Draft Pedigree", "zh": "选秀顺位天赋"},
    "is_lottery": {"en": "Lottery Capital", "zh": "乐透顺位"},
    "is_top5_pick": {"en": "Top-5 Pedigree", "zh": "前五顺位"},
    "height_in": {"en": "Height / Size", "zh": "身高尺寸"},
    "weight_lbs": {"en": "Frame / Weight", "zh": "体重对抗"},
    "rookie_high_usage": {"en": "High-Usage Rookie Role", "zh": "高球权新秀定位"},
    "mpg": {"en": "Minutes / Role", "zh": "出场时间"},
    "ppg": {"en": "Scoring Volume (PPG)", "zh": "场均得分"},
    "rpg": {"en": "Rebounding (RPG)", "zh": "场均篮板"},
    "apg": {"en": "Playmaking (APG)", "zh": "场均助攻"},
    "ts_pct": {"en": "True Shooting (TS%)", "zh": "真实命中率"},
    "rts_pct": {"en": "Era-Adjusted TS%", "zh": "时代相对真实命中率"},
    "impact_score": {"en": "Current Impact Index", "zh": "当前综合影响力"},
    "usg_proxy": {"en": "Offensive Usage", "zh": "进攻使用率"},
    "pts36": {"en": "Per-36 Scoring", "zh": "每36分钟得分"},
    "ast36": {"en": "Per-36 Playmaking", "zh": "每36分钟助攻"},
    "z_pts36": {"en": "Era Scoring Z-Score", "zh": "得分标准分"},
    "z_rts": {"en": "Efficiency Z-Score", "zh": "效率标准分"},
    "z_ast36": {"en": "Playmaking Z-Score", "zh": "组织标准分"},
    "z_stl36": {"en": "Perimeter D (Steals)", "zh": "外线抢断"},
    "z_blk36": {"en": "Rim Protection (Blocks)", "zh": "禁区封盖"},
    "delta_impact": {"en": "YoY Impact Trend", "zh": "年度成长斜率"},
}

SIM_WEIGHTS = np.array(
    [1.45, 1.05, 1.25, 0.85, 0.85, 1.10, 0.85, 0.85, 1.15, 1.15, 1.35, 1.05],
    dtype=float,
)

TARGETS = ["impact_score", "ppg", "rpg", "apg", "spg", "bpg", "ts_pct", "mpg"]
TIER_LABELS = ["fringe", "rotation", "starter", "all_star", "superstar"]

TIER_INFO = {
    "superstar": {"en": "Superstar / All-NBA", "zh": "超级巨星 / 最佳阵容", "color": "#f59e0b"},
    "all_star": {"en": "All-Star Caliber", "zh": "全明星级别", "color": "#10b981"},
    "starter": {"en": "Quality NBA Starter", "zh": "稳定首发球员", "color": "#38bdf8"},
    "rotation": {"en": "Solid Rotation Player", "zh": "合格轮换球员", "color": "#818cf8"},
    "fringe": {"en": "Fringe / Out of League", "zh": "边缘 / 发展联盟级别", "color": "#94a3b8"},
}


def impact_to_tier(peak_impact: float) -> str:
    if peak_impact >= 6.5:
        return "superstar"
    if peak_impact >= 4.2:
        return "all_star"
    if peak_impact >= 1.8:
        return "starter"
    if peak_impact >= -0.5:
        return "rotation"
    return "fringe"


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _sfloat(val: Any, default: float = 0.0) -> float:
    try:
        f = float(val)
        return default if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return default


def build_feature_row(
    history: List[Dict[str, Any]],
    pos_group: str = "W",
    apply_rookie_shrinkage: bool = True,
    bio: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    """Build DARKO-style recency-blended & draft-aware feature dict from chronological seasons."""
    assert len(history) >= 1, "history must contain at least one season"
    latest = history[-1]
    prev_list = history[-3:]
    bio = bio or {}

    raw_w_map = {1: [1.0], 2: [0.30, 0.70], 3: [0.13, 0.27, 0.60]}
    base_ws = raw_w_map[len(prev_list)]
    ws = np.array(
        [bw * max(0.25, min(1.0, _sfloat(s.get("minutes"), 600.0) / 900.0)) for bw, s in zip(base_ws, prev_list)],
        dtype=float,
    )
    if float(np.sum(ws)) <= 1e-9:
        ws = np.array(base_ws, dtype=float)
    ws = ws / float(np.sum(ws))

    def blend(col: str, default: float = 0.0) -> float:
        return float(np.sum([_sfloat(s.get(col), default) * w for s, w in zip(prev_list, ws)]))

    cur_min = _sfloat(latest.get("minutes"), 600.0)
    cur_age = _sfloat(latest.get("age"), 24.0)
    cur_exp = _sfloat(latest.get("experience"), 1.0)
    pos_id = float(POS_MAP.get(pos_group, 1))

    # Draft pedigree & physical frame
    raw_pick = bio.get("draft_pick")
    draft_pick = float(raw_pick) if (raw_pick is not None and 1 <= float(raw_pick) <= 100) else 65.0
    draft_pick_log = math.log(draft_pick)
    is_lottery = 1.0 if draft_pick <= 14.0 else 0.0
    is_top5_pick = 1.0 if draft_pick <= 5.0 else 0.0
    height_in = _sfloat(bio.get("height_in"), DEFAULT_HEIGHT.get(pos_group, 79.0)) or DEFAULT_HEIGHT.get(pos_group, 79.0)
    weight_lbs = _sfloat(bio.get("weight_lbs"), DEFAULT_WEIGHT.get(pos_group, 218.0)) or DEFAULT_WEIGHT.get(pos_group, 218.0)

    blended_mpg = blend("mpg", 18.0)
    blended_ppg = blend("ppg", 8.0)
    rookie_high_usage = 1.0 if (cur_exp <= 2.0 and blended_mpg >= 28.0 and blended_ppg >= 14.0) else 0.0

    # Empirical Bayes shrinkage: stabilize volatile shooting efficiency on <1000 min samples
    # while preserving real scoring/role signal for high-minute rookies & top lottery picks
    if apply_rookie_shrinkage and cur_min < 1100.0:
        eff_w = cur_min / (cur_min + 320.0)
        rate_w = 0.72 + 0.28 * (cur_min / (cur_min + 320.0))
    else:
        eff_w = 1.0
        rate_w = 1.0

    ts_prior = 0.565
    delta_impact = 0.0
    delta_pts36 = 0.0
    delta_rts = 0.0
    if len(history) >= 2:
        prev = history[-2]
        delta_impact = _clamp(_sfloat(latest.get("impact_score")) - _sfloat(prev.get("impact_score")), -5.0, 5.0)
        delta_pts36 = _clamp(_sfloat(latest.get("pts36")) - _sfloat(prev.get("pts36")), -10.0, 10.0)
        delta_rts = _clamp(_sfloat(latest.get("rts_pct")) - _sfloat(prev.get("rts_pct")), -0.12, 0.12)

    blended_ts = blend("ts_pct", ts_prior)
    adj_ts = blended_ts * eff_w + ts_prior * (1.0 - eff_w)
    blended_rts = blend("rts_pct", 0.0) * eff_w

    feat: Dict[str, float] = {
        "age": cur_age,
        "experience": cur_exp,
        "pos_id": pos_id,
        "draft_pick_log": draft_pick_log,
        "is_lottery": is_lottery,
        "is_top5_pick": is_top5_pick,
        "height_in": height_in,
        "weight_lbs": weight_lbs,
        "rookie_high_usage": rookie_high_usage,
        "mpg": blended_mpg,
        "minutes": cur_min,
        "ppg": blended_ppg,
        "rpg": blend("rpg", 3.5),
        "apg": blend("apg", 2.0),
        "spg": blend("spg", 0.7),
        "bpg": blend("bpg", 0.4),
        "tov": blend("tov", 1.3),
        "ts_pct": _clamp(adj_ts, 0.35, 0.78),
        "rts_pct": _clamp(blended_rts, -0.20, 0.20),
        "three_par": blend("three_par", 0.25),
        "ftr": blend("ftr", 0.24),
        "ast_tov": blend("ast_tov", 1.6),
        "pts36": blend("pts36", 14.0) * rate_w + 14.0 * (1.0 - rate_w),
        "reb36": blend("reb36", 6.0) * rate_w + 6.0 * (1.0 - rate_w),
        "ast36": blend("ast36", 3.2) * rate_w + 3.2 * (1.0 - rate_w),
        "stl36": blend("stl36", 1.0) * rate_w + 1.0 * (1.0 - rate_w),
        "blk36": blend("blk36", 0.6) * rate_w + 0.6 * (1.0 - rate_w),
        "tov36": blend("tov36", 2.0),
        "usg_proxy": blend("usg_proxy", 20.0) * rate_w + 20.0 * (1.0 - rate_w),
        "impact_score": blend("impact_score", 0.0),
        "z_pts36": blend("z_pts36", 0.0) * rate_w,
        "z_reb36": blend("z_reb36", 0.0) * rate_w,
        "z_ast36": blend("z_ast36", 0.0) * rate_w,
        "z_stl36": blend("z_stl36", 0.0) * rate_w,
        "z_blk36": blend("z_blk36", 0.0) * rate_w,
        "z_tov36": blend("z_tov36", 0.0) * rate_w,
        "z_rts": blend("z_rts", 0.0) * eff_w,
        "z_three_par": blend("z_three_par", 0.0) * rate_w,
        "z_ftr": blend("z_ftr", 0.0) * rate_w,
        "z_usg": blend("z_usg", 0.0) * rate_w,
        "delta_impact": delta_impact,
        "delta_pts36": delta_pts36,
        "delta_rts": delta_rts,
    }
    return feat


def feat_to_model_vec(feat: Dict[str, float]) -> np.ndarray:
    return np.array([_sfloat(feat.get(k), 0.0) for k in MODEL_FEATURES], dtype=float)


def feat_to_sim_vec(feat: Dict[str, float]) -> np.ndarray:
    # Include draft pedigree signal strongly for young players (experience <= 2)
    exp = _sfloat(feat.get("experience"), 3.0)
    draft_norm = (2.8 - _sfloat(feat.get("draft_pick_log"), 3.2)) / 1.4
    draft_term = draft_norm if exp <= 2.5 else draft_norm * 0.25
    vals = [
        _sfloat(feat.get("z_pts36")),
        _sfloat(feat.get("z_reb36")),
        _sfloat(feat.get("z_ast36")),
        _sfloat(feat.get("z_stl36")),
        _sfloat(feat.get("z_blk36")),
        _sfloat(feat.get("z_rts")),
        _sfloat(feat.get("z_three_par")),
        _sfloat(feat.get("z_ftr")),
        _sfloat(feat.get("z_usg")),
        (_sfloat(feat.get("mpg"), 20.0) - 22.0) / 8.5,
        _sfloat(feat.get("impact_score")) / 3.0,
        draft_term,
    ]
    return np.array(vals, dtype=float) * SIM_WEIGHTS
