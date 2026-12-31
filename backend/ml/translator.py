"""Pre-NBA Prospect Translator (High School / OTE / NCAA / G League / EuroLeague -> NBA Rookie Baseline)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import get_connection
from ml.predictor import predict_career

COMPETITION_LEVELS = {
    "hs_standard": {
        "label_en": "High School (Standard Varsity)",
        "label_zh": "高中校队（常规联赛）",
        "pts": 0.44, "reb": 0.48, "ast": 0.46, "stl": 0.42, "blk": 0.42,
        "tov": 1.18, "fg_pen": -0.095, "fg3_pen": -0.075, "mpg_base": 18.0,
        "strength_bonus": -1.2,
    },
    "hs_elite": {
        "label_en": "High School (Elite National / EYBL / Prep)",
        "label_zh": "精英高中 / EYBL / 全美预科",
        "pts": 0.60, "reb": 0.62, "ast": 0.58, "stl": 0.56, "blk": 0.56,
        "tov": 1.12, "fg_pen": -0.065, "fg3_pen": -0.048, "mpg_base": 24.0,
        "strength_bonus": -0.2,
    },
    "ote": {
        "label_en": "Overtime Elite (OTE)",
        "label_zh": "Overtime Elite (OTE)",
        "pts": 0.64, "reb": 0.65, "ast": 0.62, "stl": 0.60, "blk": 0.60,
        "tov": 1.10, "fg_pen": -0.060, "fg3_pen": -0.042, "mpg_base": 25.0,
        "strength_bonus": -0.1,
    },
    "ncaa_mid": {
        "label_en": "NCAA Mid-Major",
        "label_zh": "NCAA 中小联盟",
        "pts": 0.66, "reb": 0.66, "ast": 0.65, "stl": 0.64, "blk": 0.64,
        "tov": 1.06, "fg_pen": -0.055, "fg3_pen": -0.036, "mpg_base": 24.0,
        "strength_bonus": 0.0,
    },
    "ncaa_high": {
        "label_en": "NCAA High-Major (Power Conferences)",
        "label_zh": "NCAA 强力联盟（Power 5）",
        "pts": 0.78, "reb": 0.76, "ast": 0.76, "stl": 0.74, "blk": 0.76,
        "tov": 1.00, "fg_pen": -0.038, "fg3_pen": -0.025, "mpg_base": 28.0,
        "strength_bonus": 0.55,
    },
    "gleague": {
        "label_en": "NBA G League",
        "label_zh": "NBA 发展联盟 (G League)",
        "pts": 0.80, "reb": 0.82, "ast": 0.80, "stl": 0.78, "blk": 0.80,
        "tov": 0.96, "fg_pen": -0.030, "fg3_pen": -0.018, "mpg_base": 26.0,
        "strength_bonus": 0.50,
    },
    "euro_intl": {
        "label_en": "EuroLeague / Top International",
        "label_zh": "欧冠 / 顶级国际联赛",
        "pts": 0.94, "reb": 0.92, "ast": 0.92, "stl": 0.86, "blk": 0.88,
        "tov": 0.92, "fg_pen": -0.018, "fg3_pen": -0.010, "mpg_base": 27.0,
        "strength_bonus": 0.75,
    },
    "nba": {
        "label_en": "NBA (Direct / Hypothetical)",
        "label_zh": "NBA（直接输入 / 假设）",
        "pts": 1.0, "reb": 1.0, "ast": 1.0, "stl": 1.0, "blk": 1.0,
        "tov": 1.0, "fg_pen": 0.0, "fg3_pen": 0.0, "mpg_base": 30.0,
        "strength_bonus": 0.85,
    },
}

POS_ADJ = {
    "G": {"pts": 1.02, "reb": 0.92, "ast": 1.04, "blk": 0.85, "stl": 1.02},
    "W": {"pts": 1.00, "reb": 1.00, "ast": 1.00, "blk": 1.00, "stl": 1.00},
    "B": {"pts": 0.97, "reb": 1.06, "ast": 0.94, "blk": 1.12, "stl": 0.92},
}


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _latest_baseline() -> dict:
    try:
        conn = get_connection()
        row = conn.execute(
            "SELECT * FROM season_baselines ORDER BY season DESC LIMIT 1"
        ).fetchone()
        conn.close()
        if row:
            return dict(row)
    except Exception:
        pass
    return {
        "avg_ts": 0.58, "std_ts": 0.06,
        "avg_pts36": 15.5, "std_pts36": 5.5,
        "avg_reb36": 6.5, "std_reb36": 3.0,
        "avg_ast36": 3.8, "std_ast36": 2.4,
        "avg_stl36": 1.1, "std_stl36": 0.5,
        "avg_blk36": 0.7, "std_blk36": 0.6,
        "avg_tov36": 2.0, "std_tov36": 0.9,
        "avg_three_par": 0.39, "std_three_par": 0.19,
        "avg_ftr": 0.25, "std_ftr": 0.13,
        "avg_usg": 20.5, "std_usg": 5.5,
    }


def evaluate_custom_prospect(payload: Dict[str, Any], model: str = "legacy", *, include_drivers: bool = True) -> dict:
    name = str(payload.get("name") or "Custom Prospect").strip()
    level_key = str(payload.get("competition_level") or "hs_elite")
    if level_key not in COMPETITION_LEVELS:
        level_key = "hs_elite"
    lvl = COMPETITION_LEVELS[level_key]

    pos_group = str(payload.get("pos_group") or "W").upper()
    if pos_group not in ("G", "W", "B"):
        pos_group = "W"
    padj = POS_ADJ[pos_group]

    age = int(_clamp(float(payload.get("age") or 18), 16, 26))
    height_in = float(_clamp(float(payload.get("height_in") or 78), 67, 90))
    wingspan_in = float(_clamp(float(payload.get("wingspan_in") or height_in + 3.0), 68, 98))
    ape_index = wingspan_in - height_in

    # Optional scouting sliders (1..10, neutral=5.5)
    ath = float(_clamp(float(payload.get("athleticism") or 6.5), 1.0, 10.0))
    def_v = float(_clamp(float(payload.get("defense_versatility") or 6.0), 1.0, 10.0))
    creation = float(_clamp(float(payload.get("shot_creation") or 6.5), 1.0, 10.0))
    bbiq = float(_clamp(float(payload.get("bbiq") or 6.5), 1.0, 10.0))

    trait_boost = ((ath - 5.5) * 0.025 + (creation - 5.5) * 0.025 + (bbiq - 5.5) * 0.020)
    def_boost = (def_v - 5.5) * 0.04 + ape_index * 0.015

    # Input stats
    def stat(key, default):
        value = payload.get(key)
        return float(default if value is None else value)

    in_ppg = float(_clamp(stat("ppg", 20.0), 0.0, 55.0))
    in_rpg = float(_clamp(stat("rpg", 7.0), 0.0, 25.0))
    in_apg = float(_clamp(stat("apg", 4.0), 0.0, 18.0))
    in_spg = float(_clamp(stat("spg", 1.5), 0.0, 7.0))
    in_bpg = float(_clamp(stat("bpg", 1.0), 0.0, 8.0))
    in_tov = float(_clamp(stat("tov", 2.5), 0.0, 10.0))
    in_fg = float(_clamp(float(payload.get("fg_pct") or 48.0), 20.0, 80.0)) / 100.0
    in_fg3 = float(_clamp(stat("fg3_pct", 36.0), 0.0, 65.0)) / 100.0
    in_ft = float(_clamp(float(payload.get("ft_pct") or 78.0), 30.0, 98.0)) / 100.0
    in_3pa = float(_clamp(stat("fg3a", 4.5), 0.0, 15.0))
    in_fga = float(_clamp(float(payload.get("fga") or max(1.0, in_ppg / max(0.7, 2.0 * in_fg))), 1.0, 40.0))
    in_fta = float(_clamp(stat("fta", in_fga * 0.30), 0.0, 22.0))
    in_mpg = float(_clamp(float(payload.get("mpg") or 30.0), 8.0, 42.0))

    # Age adjustment: younger players doing this at higher levels get upside bonus
    age_factor = _clamp(1.0 + (19.0 - age) * 0.025, 0.88, 1.12)
    # Physicality & ape index factor
    size_factor = _clamp(1.0 + (ape_index - 3.0) * 0.014, 0.92, 1.09)

    mult_pts = lvl["pts"] * padj["pts"] * (1.0 + trait_boost) * _clamp(age_factor, 0.94, 1.08)
    nba_ppg = _clamp(in_ppg * mult_pts, 2.0, 28.5)
    nba_rpg = _clamp(in_rpg * lvl["reb"] * padj["reb"] * size_factor, 1.2, 13.0)
    nba_apg = _clamp(in_apg * lvl["ast"] * padj["ast"] * (1.0 + (bbiq - 5.5) * 0.028), 0.5, 9.5)
    nba_spg = _clamp(in_spg * lvl["stl"] * padj["stl"] * (1.0 + def_boost), 0.3, 2.5)
    nba_bpg = _clamp(in_bpg * lvl["blk"] * padj["blk"] * size_factor * (1.0 + def_boost), 0.1, 3.6)
    nba_tov = _clamp(in_tov * lvl["tov"] * (1.0 - (bbiq - 5.5) * 0.02), 0.6, 4.8)

    # Free-throw% heavily informs translated NBA 3PT shooting
    ft_signal_3p = 0.18 + 0.23 * in_ft
    raw_3p_proj = 0.62 * (in_fg3 + lvl["fg3_pen"]) + 0.38 * ft_signal_3p
    nba_fg3_pct = _clamp(raw_3p_proj, 0.22, 0.44)
    nba_fg_pct = _clamp(in_fg + lvl["fg_pen"] + (ath - 5.5) * 0.004, 0.35, 0.64)
    nba_ft_pct = _clamp(in_ft - 0.02, 0.48, 0.92)

    three_par = _clamp(in_3pa / max(1.0, in_fga), 0.02, 0.85)
    ftr = _clamp(in_fta / max(1.0, in_fga), 0.08, 0.85)
    nba_fga = max(2.5, (in_fga * lvl["pts"] * 0.98))
    nba_fta = nba_fga * ftr
    nba_tsa = nba_fga + 0.44 * nba_fta
    nba_ts = _clamp(nba_ppg / max(0.5, 2.0 * nba_tsa), 0.43, 0.68)
    # Smooth TS with translated FG/3P/FT
    approx_efg = nba_fg_pct + 0.5 * three_par * nba_fg3_pct * 0.45
    nba_ts = _clamp(0.55 * nba_ts + 0.45 * (approx_efg + 0.05 * nba_ft_pct), 0.44, 0.67)

    # Minutes scaled by projected NBA readiness
    mpg_score = lvl["mpg_base"] + (nba_ppg - 10.0) * 0.45 + (ath - 5.5) * 0.4 + (def_v - 5.5) * 0.35
    nba_mpg = _clamp(mpg_score, 14.0, 35.0)
    nba_minutes = nba_mpg * 68.0

    scale36 = 36.0 / max(nba_mpg, 10.0)
    pts36 = _clamp(nba_ppg * scale36, 4.0, 34.0)
    reb36 = _clamp(nba_rpg * scale36, 2.0, 16.0)
    ast36 = _clamp(nba_apg * scale36, 1.0, 12.0)
    stl36 = _clamp(nba_spg * scale36, 0.3, 3.5)
    blk36 = _clamp(nba_bpg * scale36, 0.1, 4.8)
    tov36 = _clamp(nba_tov * scale36, 0.8, 5.5)
    usg_proxy = _clamp(((nba_fga + 0.44 * nba_fta + nba_tov) * scale36) * 0.95, 10.0, 34.0)

    base = _latest_baseline()
    rts = nba_ts - base["avg_ts"]
    z_pts = _clamp((pts36 - base["avg_pts36"]) / base["std_pts36"], -3.0, 3.5)
    z_reb = _clamp((reb36 - base["avg_reb36"]) / base["std_reb36"], -3.0, 3.5)
    z_ast = _clamp((ast36 - base["avg_ast36"]) / base["std_ast36"], -3.0, 3.5)
    z_stl = _clamp((stl36 - base["avg_stl36"]) / base["std_stl36"], -3.0, 3.5)
    z_blk = _clamp((blk36 - base["avg_blk36"]) / base["std_blk36"], -3.0, 3.5)
    z_tov = _clamp((tov36 - base["avg_tov36"]) / base["std_tov36"], -3.0, 3.5)
    z_rts = _clamp(rts / base["std_ts"], -3.0, 3.5)
    z_3par = _clamp((three_par - base["avg_three_par"]) / base["std_three_par"], -3.0, 3.5)
    z_ftr = _clamp((ftr - base["avg_ftr"]) / base["std_ftr"], -3.0, 3.5)
    z_usg = _clamp((usg_proxy - base["avg_usg"]) / base["std_usg"], -3.0, 3.5)

    nba_impact = _clamp(
        1.65 * z_pts + 1.15 * z_rts + 1.05 * z_ast + 0.65 * z_reb
        + 0.72 * z_stl + 0.58 * z_blk - 0.75 * z_tov
        + 0.14 * (nba_mpg - 22.0) + lvl["strength_bonus"] * 0.45,
        -4.5, 8.5,
    )

    rookie_age = max(19, age + (1 if level_key.startswith("hs") else 0))
    synth_season = {
        "season": 2027,
        "age": rookie_age,
        "experience": 1,
        "gp": 68,
        "mpg": round(nba_mpg, 1),
        "minutes": round(nba_minutes, 1),
        "ppg": round(nba_ppg, 1),
        "rpg": round(nba_rpg, 1),
        "apg": round(nba_apg, 1),
        "spg": round(nba_spg, 1),
        "bpg": round(nba_bpg, 1),
        "tov": round(nba_tov, 1),
        "ts_pct": round(nba_ts, 4),
        "efg_pct": round(approx_efg, 4),
        "rts_pct": round(rts, 4),
        "three_par": round(three_par, 4),
        "ftr": round(ftr, 4),
        "ast_tov": round(nba_apg / max(nba_tov, 0.35), 2),
        "pts36": round(pts36, 1),
        "reb36": round(reb36, 1),
        "ast36": round(ast36, 1),
        "stl36": round(stl36, 1),
        "blk36": round(blk36, 1),
        "tov36": round(tov36, 1),
        "usg_proxy": round(usg_proxy, 1),
        "impact_score": round(nba_impact, 2),
        "z_pts36": round(z_pts, 3),
        "z_reb36": round(z_reb, 3),
        "z_ast36": round(z_ast, 3),
        "z_stl36": round(z_stl, 3),
        "z_blk36": round(z_blk, 3),
        "z_tov36": round(z_tov, 3),
        "z_rts": round(z_rts, 3),
        "z_three_par": round(z_3par, 3),
        "z_ftr": round(z_ftr, 3),
        "z_usg": round(z_usg, 3),
    }

    # Infer draft pedigree proxy from competition tier + translated impact for draft-aware model
    inferred_pick = 1 if (nba_impact >= 1.2 and rookie_age <= 20) else (
        4 if (nba_impact >= 0.3 and rookie_age <= 20) else (
            10 if nba_impact >= -0.5 else (22 if nba_impact >= -1.5 else 42)
        )
    )
    if level_key == "hs_standard":
        inferred_pick = min(55, inferred_pick + 14)

    projection = predict_career(
        history=[synth_season],
        pos_group=pos_group,
        player_name=name,
        exclude_player_id=None,
        apply_rookie_shrinkage=True,
        comp_blend_weight=0.40,
        age_override=rookie_age,
        base_season=2027,
        model=model,
        include_drivers=include_drivers,
        bio={
            "draft_pick": inferred_pick,
            "height_in": height_in,
            "weight_lbs": float(payload.get("weight_lbs") or 210.0),
        },
    )

    return {
        "competition_level": level_key,
        "competition_label_en": lvl["label_en"],
        "competition_label_zh": lvl["label_zh"],
        "input_summary": {
            "name": name,
            "age": age,
            "pos_group": pos_group,
            "height_in": height_in,
            "wingspan_in": wingspan_in,
            "ape_index": round(ape_index, 1),
            "ppg": in_ppg, "rpg": in_rpg, "apg": in_apg,
            "spg": in_spg, "bpg": in_bpg, "tov": in_tov,
            "fg_pct": round(in_fg * 100.0, 1),
            "fg3_pct": round(in_fg3 * 100.0, 1),
            "ft_pct": round(in_ft * 100.0, 1),
        },
        "translated_rookie_stats": {
            "nba_rookie_age": rookie_age,
            "mpg": synth_season["mpg"],
            "ppg": synth_season["ppg"],
            "rpg": synth_season["rpg"],
            "apg": synth_season["apg"],
            "spg": synth_season["spg"],
            "bpg": synth_season["bpg"],
            "tov": synth_season["tov"],
            "fg_pct": round(nba_fg_pct * 100.0, 1),
            "fg3_pct": round(nba_fg3_pct * 100.0, 1),
            "ft_pct": round(nba_ft_pct * 100.0, 1),
            "ts_pct": round(nba_ts * 100.0, 1),
            "impact_score": synth_season["impact_score"],
        },
        "projection": projection,
    }
