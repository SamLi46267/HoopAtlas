"""100-Question Playstyle DNA Evaluator — anchored to Stable NBA Starters only."""
from __future__ import annotations

import json
import math
import sqlite3
import sys
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import DB_PATH, SCHEMA_PATH, get_connection
from data.ingest import recompute_baselines_starters_and_dna
from data.research import FIRST, RESEARCH

QUESTIONS_PATH = ROOT / "data" / "questions_100.json"

DNA_DIMS = [
    "scoring_gravity",
    "three_pt_spacing",
    "rim_pressure",
    "playmaking_vision",
    "efficiency_discipline",
    "on_ball_creation",
    "perimeter_defense",
    "rim_protection",
    "rebounding_physicality",
    "pace_versatility",
]

DIM_LABELS = {
    "scoring_gravity": {"en": "Scoring Gravity", "zh": "得分牵制"},
    "three_pt_spacing": {"en": "3PT Spacing", "zh": "三分空间"},
    "rim_pressure": {"en": "Rim Pressure", "zh": "冲击篮筐"},
    "playmaking_vision": {"en": "Playmaking Vision", "zh": "组织视野"},
    "efficiency_discipline": {"en": "Efficiency & Discipline", "zh": "效率与纪律"},
    "on_ball_creation": {"en": "On-Ball Creation", "zh": "持球创造"},
    "perimeter_defense": {"en": "Perimeter Defense", "zh": "外线防守"},
    "rim_protection": {"en": "Rim Protection", "zh": "护框威慑"},
    "rebounding_physicality": {"en": "Rebounding & Physicality", "zh": "篮板与对抗"},
    "pace_versatility": {"en": "Pace & Versatility", "zh": "节奏与全能"},
}

# Order-sensitive rank decay: #1 strongly boosts trait, #4 strongly suppresses trait
RANK_DECAY = [1.00, 0.45, -0.25, -0.85]

_QUESTIONS_CACHE: dict | None = None

_STARTER_SQL = """
    SELECT p.player_id, p.full_name, p.position, p.pos_group, p.headshot_url,
           p.latest_team, p.latest_season, p.starter_seasons_hist,
           p.is_stable_starter, p.is_active_starter, d.*
    FROM player_dna d JOIN players p USING(player_id)
"""


@lru_cache(maxsize=1)
def _historical_starters() -> list[dict]:
    if not RESEARCH.is_file():
        return []
    with closing(sqlite3.connect(":memory:", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf8"))
        conn.execute("ATTACH DATABASE ? AS archive", (RESEARCH.as_uri() + "?mode=ro",))
        if not conn.execute("SELECT 1 FROM archive.sqlite_master WHERE type='table' AND name='player_seasons'").fetchone():
            return []
        conn.execute("ATTACH DATABASE ? AS legacy", (DB_PATH.as_uri() + "?mode=ro",))
        fields = "player_id, full_name, position, pos_group, headshot_url, latest_team, latest_season"
        conn.execute(f"""
            INSERT INTO players ({fields})
            SELECT {fields} FROM archive.players
            UNION ALL
            SELECT {fields} FROM legacy.players
            WHERE player_id IN (SELECT player_id FROM archive.player_seasons)
        """)
        conn.execute("INSERT INTO player_seasons SELECT * FROM archive.player_seasons WHERE season BETWEEN ? AND 2000", (FIRST,))
        conn.execute("UPDATE player_seasons SET double_doubles=COALESCE(double_doubles,0), triple_doubles=COALESCE(triple_doubles,0)")
        conn.execute("""UPDATE players SET
            latest_season=(SELECT max(s.season) FROM player_seasons s WHERE s.player_id=players.player_id),
            latest_team=(SELECT s.team FROM player_seasons s WHERE s.player_id=players.player_id ORDER BY s.season DESC LIMIT 1)
        """)
        conn.commit()
        conn.execute("DETACH DATABASE archive")
        conn.execute("DETACH DATABASE legacy")
        recompute_baselines_starters_and_dna(conn)
        return [dict(row, quiz_era="1990s") for row in conn.execute(
            _STARTER_SQL + " WHERE p.is_stable_starter=1")]


def starter_pool(include_history: bool = True) -> list[dict]:
    with closing(get_connection()) as conn:
        rows = [dict(row) for row in conn.execute(
            _STARTER_SQL + " WHERE p.is_stable_starter=1 OR p.is_active_starter=1")]
    return rows + (_historical_starters() if include_history else [])


def load_questions() -> dict:
    global _QUESTIONS_CACHE
    if _QUESTIONS_CACHE is None:
        _QUESTIONS_CACHE = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    return _QUESTIONS_CACHE


def _assign_user_archetype(dna: Dict[str, float]) -> Tuple[str, str, str, str]:
    sg = dna["scoring_gravity"]
    tp = dna["three_pt_spacing"]
    rp = dna["rim_pressure"]
    pm = dna["playmaking_vision"]
    ef = dna["efficiency_discipline"]
    ob = dna["on_ball_creation"]
    pd = dna["perimeter_defense"]
    rim = dna["rim_protection"]
    reb = dna["rebounding_physicality"]
    pace = dna["pace_versatility"]

    if rim >= 72 and reb >= 68 and tp >= 58:
        return (
            "Stretch Rim-Protecting Big",
            "空间型护框内线",
            "You anchor the paint defensively while spacing defenses out to the perimeter on offense.",
            "你在防守端镇守禁区、送出护框威慑，进攻端又能拉到外线为队友拉开空间。",
        )
    if rim >= 72 and pm >= 60 and reb >= 66:
        return (
            "Playmaking Interior Hub",
            "策应型全能内线中枢",
            "You defend the glass and rim while dissecting coverages from the elbow, post, and short-roll.",
            "你在内线保护篮板并护框，同时能在肘区、低位与短顺下像控卫一样策应全队。",
        )
    if rim >= 72 and reb >= 68:
        return (
            "Paint Anchor & Rim Protector",
            "禁区守护神 / 护框中锋",
            "You dominate the paint through verticality, glass control, screens, and high-efficiency finishing.",
            "你靠垂直起跳护框、强势篮板卡位、高质量掩护和高效率终结统治禁区。",
        )
    if ob >= 72 and pm >= 72 and sg >= 68:
        return (
            "Heliocentric Offensive Engine",
            "持球大核 / 进攻发起引擎",
            "You bend entire defenses with your handle, pull-up threat, and rapid pick-and-roll reads.",
            "你凭借持球威胁、挡拆阅读和全能出球能力，一人撑起球队的进攻引擎。",
        )
    if pm >= 74 and pd >= 60 and sg < 68:
        return (
            "Two-Way Floor General",
            "攻防兼备指挥官后卫",
            "You orchestrate the game with low-mistake reads while applying intense perimeter defense.",
            "你用精准的组织串联掌控节奏，同时在外线防守端给予对手窒息压迫。",
        )
    if pm >= 74:
        return (
            "Pass-First Floor General",
            "组织型球场大脑",
            "You stay two passes ahead of the defense, creating easy shots for everyone around you.",
            "你总是领先防守两步看清传球路线，源源不断地为队友制造轻松得分机会。",
        )
    if tp >= 74 and ob >= 66 and sg >= 68:
        return (
            "Pull-Up Sharpshooting Creator",
            "持投三分射手 / 进攻核心",
            "Your deep range and off-the-dribble shot-making stretch defenses past their breaking point.",
            "你超远的射程和自主持球投射能力，能够强行拉爆对手的防线空间。",
        )
    if tp >= 72 and pd >= 62 and ob < 66:
        return (
            "3-and-D Perimeter Wing",
            "3D 顶级侧翼防守射手",
            "Every winning team needs you: lockdown point-of-attack defense paired with reliable spacing.",
            "每支争冠球队都渴望的拼图：顶级外线单防锁死核心，搭配冷血稳定的无球三分。",
        )
    if tp >= 74 and ob < 62:
        return (
            "Movement Catch-and-Shoot Specialist",
            "无球跑位空间射手",
            "You warp the court without dominating the ball, punishing every screen and closeout.",
            "无需大量球权，你靠不知疲倦的无球跑位、绕掩护接球投篮撕裂防线。",
        )
    if (pd >= 62 or rim >= 62) and rp >= 62 and sg >= 62:
        return (
            "Two-Way Slashing Playmaker",
            "攻防一体冲击型侧翼",
            "You pressure the rim downhill, playmake off advantage creation, and defend multiple spots.",
            "你能持球强突篮下制造杀伤、在包夹中分球，同时在防守端换防多个位置。",
        )
    if sg >= 72 and rp >= 66:
        return (
            "Three-Level Slasher & Scorer",
            "三威胁突破得分手",
            "You hunt buckets at all three levels and thrive attacking defenders straight to the rim.",
            "你精通三层进攻，擅长用犀利的第一步和对抗持续冲击篮筐终结得分。",
        )
    if pace >= 70 and pm >= 58 and reb >= 58:
        return (
            "All-Around Versatile Connector",
            "全能型转换枢纽",
            "You impact every box-score column through pace, smart cuts, rebounding, and sharp decisions.",
            "你凭借转换速度、聪明空切、篮板拼抢和稳健决策，在数据栏每一项都留下贡献。",
        )
    if pd >= 70 and ef >= 56:
        return (
            "Perimeter Stopper & Energy Wing",
            "外线大锁 / 能量型拼图",
            "You bring relentless motor, disruptive hands, and winning hustle plays on every trip.",
            "你每回合都倾注十足能量，用积极的缠绕防守和脏活累活改变比赛走势。",
        )
    return (
        "Balanced Two-Way Starter",
        "均衡型团队首发球员",
        "You adapt seamlessly to whatever your squad needs — smart, scalable, and steady on both ends.",
        "你能根据球队需要随时切换角色，在攻防两端都保持冷静、稳健且高适配度。",
    )


def evaluate_playstyle_quiz(answers: Dict[str, Any], era_filter: str = "all") -> dict:
    """Score 100 bilingual questions (with rank-decay ordering) and match Top 3 Stable NBA Starters."""
    data = load_questions()
    questions = data["questions"]

    raw_scores = np.zeros(len(DNA_DIMS), dtype=float)
    max_possible = np.zeros(len(DNA_DIMS), dtype=float)
    pos_bias_sum = 0.0
    pos_bias_weight = 0.0
    answered_count = 0

    dim_to_idx = {d: i for i, d in enumerate(DNA_DIMS)}

    for q in questions:
        qid = str(q["id"])
        qtype = q["type"]
        ans = answers.get(qid)
        if ans is None:
            continue

        # Track theoretical range per dimension for clean 0..100 normalization
        if qtype in ("playbook_order", "order"):
            opts = q["options"]
            opt_map = {o["key"]: o for o in opts}
            if isinstance(ans, list) and len(ans) >= 2:
                answered_count += 1
                # Normalize valid unique keys in order
                ordered_keys = [k for k in ans if k in opt_map]
                for rank_idx, key in enumerate(ordered_keys[:4]):
                    decay = RANK_DECAY[rank_idx]
                    wdict = opt_map[key].get("weights", {})
                    for dk, dv in wdict.items():
                        if dk in dim_to_idx:
                            raw_scores[dim_to_idx[dk]] += decay * float(dv)
                    pb = opt_map[key].get("pos_bias")
                    if pb is not None:
                        pos_bias_sum += decay * float(pb)
                        pos_bias_weight += abs(decay)
                # Theoretical scale contribution (sum of top abs weights)
                for o in opts:
                    for dk, dv in o.get("weights", {}).items():
                        if dk in dim_to_idx:
                            max_possible[dim_to_idx[dk]] += 0.55 * abs(float(dv))

        elif qtype in ("playbook_choice", "choice"):
            opts = q["options"]
            opt_map = {o["key"]: o for o in opts}
            if isinstance(ans, str) and ans in opt_map:
                answered_count += 1
                chosen = opt_map[ans]
                wdict = chosen.get("weights", {})
                for dk, dv in wdict.items():
                    if dk in dim_to_idx:
                        raw_scores[dim_to_idx[dk]] += float(dv) * 1.35
                pb = chosen.get("pos_bias")
                if pb is not None:
                    pos_bias_sum += float(pb) * 1.35
                    pos_bias_weight += 1.35
                for o in opts:
                    for dk, dv in o.get("weights", {}).items():
                        if dk in dim_to_idx:
                            max_possible[dim_to_idx[dk]] += 0.45 * abs(float(dv)) * 1.35

        elif qtype == "scale":
            try:
                val = int(ans)
            except (TypeError, ValueError):
                continue
            if 1 <= val <= 5:
                answered_count += 1
                centered = (val - 3) / 2.0  # -1.0 .. +1.0
                if q.get("reverse"):
                    centered = -centered
                wdict = q.get("weights", {})
                for dk, dv in wdict.items():
                    if dk in dim_to_idx:
                        raw_scores[dim_to_idx[dk]] += centered * float(dv)
                        max_possible[dim_to_idx[dk]] += abs(float(dv))
                pb = q.get("pos_bias")
                if pb is not None:
                    pos_bias_sum += centered * float(pb)
                    pos_bias_weight += abs(float(pb))

    # Map normalized scores to 0..100 starter-aligned distribution (spread spans 8..96 cleanly)
    # Use dimension-relative calibration so distinct strengths reach 88-96 and weaknesses drop to 12-25
    norm_ratios = np.zeros(len(DNA_DIMS), dtype=float)
    for i in range(len(DNA_DIMS)):
        denom = max(3.0, max_possible[i] * 0.44)
        norm_ratios[i] = float(np.clip(raw_scores[i] / denom, -2.2, 2.2))

    # Combine absolute signal with within-user z-contrast so dominant traits clearly separate
    r_mean = float(np.mean(norm_ratios))
    r_std = max(0.35, float(np.std(norm_ratios)))
    user_vec = np.zeros(len(DNA_DIMS), dtype=float)
    for i in range(len(DNA_DIMS)):
        rel = (norm_ratios[i] - r_mean) / r_std
        blended = 0.65 * norm_ratios[i] + 0.35 * np.clip(rel, -1.9, 1.9)
        user_vec[i] = float(np.clip(51.0 + 44.0 * math.tanh(blended * 0.95), 6.0, 97.0))

    user_dna = {dim: round(float(user_vec[i]), 1) for i, dim in enumerate(DNA_DIMS)}

    # User implied position score (0=Guard, 50=Wing, 100=Big)
    raw_pb = (pos_bias_sum / pos_bias_weight) if pos_bias_weight > 0.5 else 0.0
    user_pos_score = float(np.clip(50.0 + 48.0 * math.tanh(raw_pb * 1.65), 4.0, 96.0))

    arch_en, arch_zh, desc_en, desc_zh = _assign_user_archetype(user_dna)

    rows = starter_pool(include_history=era_filter in ("all", "1990s"))
    candidates = []
    for r in rows:
        if era_filter == "active":
            if r["is_active_starter"]:
                candidates.append(r)
            continue
        if not r["is_stable_starter"]:
            continue
        if r.get("quiz_era") == "1990s":
            if era_filter in ("all", "1990s"):
                candidates.append(r)
            continue
        if era_filter == "1990s":
            continue
        if era_filter in ("2000s", "2010s", "2020s"):
            py = str(r["prime_years"] or "")
            try:
                yr0 = int(py[:4]) + 1
            except ValueError:
                yr0 = int(r["latest_season"] or 2020)
            if era_filter == "2000s" and not (2000 <= yr0 <= 2009):
                continue
            if era_filter == "2010s" and not (2010 <= yr0 <= 2019):
                continue
            if era_filter == "2020s" and not (yr0 >= 2020):
                continue
        candidates.append(r)

    # Pure style-shape matching: z-standardized cosine similarity + magnitude alignment + position fit
    u_centered = user_vec - float(np.mean(user_vec))
    u_norm = float(np.linalg.norm(u_centered)) or 1.0

    # Emphasize user's top-3 strongest signature traits slightly so iconic identity matches shine
    trait_emphasis = 1.0 + 0.55 * np.clip(np.abs(user_vec - 50.0) / 45.0, 0.0, 1.0)

    scored = []
    for r in candidates:
        p_vec = np.array([float(r[d]) for d in DNA_DIMS], dtype=float)
        p_centered = p_vec - float(np.mean(p_vec))
        p_norm = float(np.linalg.norm(p_centered)) or 1.0

        # Weighted cosine similarity on style shape
        uw = u_centered * trait_emphasis
        pw = p_centered * trait_emphasis
        cos_sim = float(np.dot(uw, pw) / ((float(np.linalg.norm(uw)) or 1.0) * (float(np.linalg.norm(pw)) or 1.0)))
        cos_01 = (cos_sim + 1.0) / 2.0

        # Weighted Euclidean similarity
        euc = float(np.sqrt(np.sum(((user_vec - p_vec) ** 2) * trait_emphasis) / np.sum(trait_emphasis)))
        euc_01 = max(0.0, 1.0 - euc / 52.0)

        pos_diff = abs(user_pos_score - float(r["pos_score"] or 50.0))
        pos_01 = max(0.0, 1.0 - pos_diff / 90.0)

        blend = 0.58 * cos_01 + 0.30 * euc_01 + 0.12 * pos_01
        match_pct = round(float(np.clip(54.0 + blend * 44.5, 50.0, 98.8)), 1)

        # Shared traits (closest high dimensions) & biggest difference
        diffs = [(d, abs(user_vec[i] - p_vec[i]), (user_vec[i] + p_vec[i]) / 2.0) for i, d in enumerate(DNA_DIMS)]
        # Rank shared traits preferring high average + low difference
        shared_sorted = sorted(diffs, key=lambda x: x[1] - 0.15 * x[2])
        shared_traits = [
            {
                "dim": d,
                "label_en": DIM_LABELS[d]["en"],
                "label_zh": DIM_LABELS[d]["zh"],
                "user_score": round(float(user_vec[DNA_DIMS.index(d)]), 1),
                "player_score": round(float(p_vec[DNA_DIMS.index(d)]), 1),
            }
            for d, _, _ in shared_sorted[:3]
        ]
        diff_top = max(diffs, key=lambda x: x[1])
        key_diff = {
            "dim": diff_top[0],
            "label_en": DIM_LABELS[diff_top[0]]["en"],
            "label_zh": DIM_LABELS[diff_top[0]]["zh"],
            "user_score": round(float(user_vec[DNA_DIMS.index(diff_top[0])]), 1),
            "player_score": round(float(p_vec[DNA_DIMS.index(diff_top[0])]), 1),
        }

        scored.append(
            {
                "rank": 0,
                "player_id": r["player_id"],
                "full_name": r["full_name"],
                "position": r["position"],
                "pos_group": r["pos_group"],
                "headshot_url": r["headshot_url"],
                "latest_team": r["latest_team"],
                "starter_seasons_hist": int(r["starter_seasons_hist"]),
                "is_stable_starter": bool(r["is_stable_starter"]),
                "is_active_starter": bool(r["is_active_starter"]),
                "prime_years": r["prime_years"],
                "archetype_en": r["archetype_en"],
                "archetype_zh": r["archetype_zh"],
                "match_pct": match_pct,
                "raw_score": blend,
                "prime_stats": {
                    "ppg": r["prime_ppg"],
                    "rpg": r["prime_rpg"],
                    "apg": r["prime_apg"],
                    "spg": r["prime_spg"],
                    "bpg": r["prime_bpg"],
                    "ts_pct": r["prime_ts"],
                },
                "dna": {d: round(float(r[d]), 1) for d in DNA_DIMS},
                "shared_traits": shared_traits,
                "key_difference": key_diff,
            }
        )

    scored.sort(key=lambda x: x["raw_score"], reverse=True)
    top3 = []
    seen = set()
    for item in scored:
        if item["player_id"] not in seen:
            seen.add(item["player_id"])
            top3.append(item)
        if len(top3) == 3:
            break
    for i, item in enumerate(top3):
        item["rank"] = i + 1
        item.pop("raw_score", None)

    return {
        "answered_count": answered_count,
        "total_questions": len(questions),
        "era_filter": era_filter,
        "pool_size": len({r["player_id"] for r in candidates}),
        "user_pos_score": round(user_pos_score, 1),
        "archetype_en": arch_en,
        "archetype_zh": arch_zh,
        "description_en": desc_en,
        "description_zh": desc_zh,
        "user_dna": user_dna,
        "dim_labels": DIM_LABELS,
        "top_matches": top3,
    }
