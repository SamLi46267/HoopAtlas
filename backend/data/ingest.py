"""Ingest 2000-01 through 2026-27 NBA player stats from ESPN public API into SQLite.

Usage:
    python backend/data/ingest.py                # Full ingest (2001..2027)
    python backend/data/ingest.py --current-only # Fast refresh of 2026-27 season
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np

# Allow running both as module and as standalone script
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import DB_PATH, get_connection, init_db, set_meta

ESPN_STATS_URL = (
    "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/"
    "statistics/byathlete"
)
ESPN_BULK_ATHLETES_URL = (
    "https://sports.core.api.espn.com/v3/sports/basketball/nba/athletes?limit=1000"
)
ESPN_ATHLETE_PROFILE_URL = (
    "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/athletes/{player_id}"
)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NBAProspectLab/1.0"}

START_SEASON = 2001
CURRENT_SEASON = 2027

FEATURED_PLAYER_IDS = [
    "5142718",  # AJ Dybantsa (2026-27 rookie)
    "5104157",  # Victor Wembanyama
    "3945274",  # Luka Doncic
    "1966",     # LeBron James
    "3975",     # Stephen Curry
    "4278073",  # Shai Gilgeous-Alexander
    "3112335",  # Nikola Jokic
    "3032977",  # Giannis Antetokounmpo
    "4065648",  # Jayson Tatum
    "4594268",  # Anthony Edwards
    "110",      # Kobe Bryant
    "3202",     # Kevin Durant
]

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


def safe_float(val: Any, default: float = 0.0) -> float:
    if val is None or val == "" or val == "--":
        return default
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default


def safe_int(val: Any, default: int = 0) -> int:
    return int(round(safe_float(val, float(default))))


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def parse_height_str(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    m = re.search(r"(\d+)\s*'\s*(\d+)", str(text))
    if m:
        return float(int(m.group(1)) * 12 + int(m.group(2)))
    return None


def parse_weight_str(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    m = re.search(r"(\d+)", str(text))
    if m:
        return float(int(m.group(1)))
    return None


def parse_draft_info(text: Optional[str]) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    """Parse ESPN displayDraft e.g. '2026: Rd 1, Pk 1 (WSH)' -> (2026, 1, 1)."""
    if not text:
        return None, None, None
    s = str(text)
    m = re.search(r"(\d{4}).*?Rd\s*(\d+).*?Pk\s*(\d+)", s, re.IGNORECASE)
    if m:
        yr, rd, pk = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1975 <= yr <= 2030 and 1 <= pk <= 120:
            return yr, rd, pk
    m2 = re.search(r"(\d{4}).*?Pick\s*(\d+)", s, re.IGNORECASE)
    if m2:
        yr, pk = int(m2.group(1)), int(m2.group(2))
        return yr, (1 if pk <= 30 else 2), pk
    return None, None, None


def classify_pos_group(pos: Optional[str], height_in: Optional[float] = None) -> str:
    p = (pos or "").upper().strip()
    if p in {"PG", "SG", "G"}:
        return "G"
    if p in {"SF", "F", "G-F", "F-G"}:
        return "W"
    if p in {"PF", "C", "F-C", "C-F"}:
        return "B"
    if height_in is not None and height_in > 0:
        if height_in <= 76:
            return "G"
        if height_in <= 80:
            return "W"
        return "B"
    return "W"


def compute_season_age(
    season: int,
    current_age: Optional[int],
    debut_year: Optional[int],
    birth_year: Optional[int],
    birth_month: Optional[int],
) -> int:
    if birth_year is not None and 1955 <= birth_year <= 2012:
        age = season - birth_year
        if birth_month is not None and birth_month > 2:
            age -= 1
        return int(clamp(age, 18, 45))

    derived: Optional[int] = None
    if current_age is not None and 18 <= current_age <= 95:
        derived = current_age - (CURRENT_SEASON - season)

    if derived is not None:
        min_expected = 18
        if debut_year is not None and 1975 <= debut_year <= CURRENT_SEASON:
            min_expected = max(18, 18 + (season - debut_year) - 3)
        if 18 <= derived <= 44 and derived >= min_expected:
            return int(derived)

    if debut_year is not None and 1975 <= debut_year <= CURRENT_SEASON:
        return int(clamp(19 + (season - debut_year), 18, 43))

    return 24


def fetch_json_with_retry(
    client: httpx.Client, url: str, params: Optional[dict] = None, retries: int = 3
) -> dict:
    last_err: Optional[Exception] = None
    for attempt in range(retries):
        try:
            resp = client.get(url, params=params, headers=HEADERS, timeout=20.0)
            resp.raise_for_status()
            return resp.json()
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed fetching {url} after {retries} retries: {last_err}")


def fetch_bulk_biometrics(client: httpx.Client) -> Dict[str, dict]:
    bio: Dict[str, dict] = {}
    try:
        data = fetch_json_with_retry(client, ESPN_BULK_ATHLETES_URL)
        for item in data.get("items", []):
            pid = str(item.get("id", "")).strip()
            if not pid:
                continue
            dob = item.get("dateOfBirth")
            byear, bmonth = None, None
            if isinstance(dob, str) and len(dob) >= 7:
                try:
                    byear = int(dob[:4])
                    bmonth = int(dob[5:7])
                except ValueError:
                    pass
            ht = safe_float(item.get("height"), 0.0) or None
            wt = safe_float(item.get("weight"), 0.0) or None
            bio[pid] = {
                "birth_year": byear,
                "birth_month": bmonth,
                "height_in": ht,
                "weight_lbs": wt,
            }
    except Exception as exc:
        print(f"[warn] Bulk biometrics skipped: {exc}")
    return bio


def enrich_player_profile(player_id: str, conn=None) -> Optional[dict]:
    """Lazily fetch height/weight/draft/headshot from ESPN individual athlete profile."""
    try:
        with httpx.Client() as client:
            data = fetch_json_with_retry(
                client, ESPN_ATHLETE_PROFILE_URL.format(player_id=player_id), retries=2
            )
    except Exception:
        return None

    ath = data.get("athlete") or {}
    ht = parse_height_str(ath.get("displayHeight"))
    wt = parse_weight_str(ath.get("displayWeight"))
    draft_info = ath.get("displayDraft") or None
    d_yr, d_rd, d_pk = parse_draft_info(draft_info)
    headshot = (ath.get("headshot") or {}).get("href") or None

    dob = ath.get("dateOfBirth")
    byear, bmonth = None, None
    if isinstance(dob, str) and len(dob) >= 7:
        try:
            byear = int(dob[:4])
            bmonth = int(dob[5:7])
        except ValueError:
            pass

    if conn is not None:
        conn.execute(
            """
            UPDATE players
            SET height_in = COALESCE(?, height_in),
                weight_lbs = COALESCE(?, weight_lbs),
                draft_info = COALESCE(?, draft_info),
                draft_year = COALESCE(?, draft_year),
                draft_round = COALESCE(?, draft_round),
                draft_pick = COALESCE(?, draft_pick),
                headshot_url = COALESCE(?, headshot_url),
                birth_year = COALESCE(?, birth_year),
                birth_month = COALESCE(?, birth_month),
                enriched = 1
            WHERE player_id = ?
            """,
            (ht, wt, draft_info, d_yr, d_rd, d_pk, headshot, byear, bmonth, player_id),
        )
        conn.commit()
    return {
        "height_in": ht,
        "weight_lbs": wt,
        "draft_info": draft_info,
        "draft_year": d_yr,
        "draft_round": d_rd,
        "draft_pick": d_pk,
        "headshot_url": headshot,
        "birth_year": byear,
        "birth_month": bmonth,
    }


def fetch_season_players(client: httpx.Client, season: int) -> List[dict]:
    """Fetch every player-season row for a given NBA regular season (ESPN end-year)."""
    all_rows: List[dict] = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        data = fetch_json_with_retry(
            client,
            ESPN_STATS_URL,
            params={
                "season": season,
                "seasontype": 2,
                "limit": 500,
                "page": page,
                "isqualified": "false",
            },
        )
        pag = data.get("pagination") or {}
        total_pages = max(1, int(pag.get("pages") or 1))
        cat_meta = {
            c.get("name"): c.get("names", []) for c in (data.get("categories") or [])
        }
        cat_order = [c.get("name") for c in (data.get("categories") or [])]

        for entry in data.get("athletes") or []:
            ath = entry.get("athlete") or {}
            pid = str(ath.get("id") or "").strip()
            if not pid:
                continue

            stats: Dict[str, float] = {}
            for idx, cobj in enumerate(entry.get("categories") or []):
                cname = cobj.get("name") or (cat_order[idx] if idx < len(cat_order) else "")
                names = cat_meta.get(cname, [])
                totals = cobj.get("totals") or []
                for k, v in zip(names, totals):
                    stats[k] = safe_float(v, 0.0)

            gp = safe_int(stats.get("gamesPlayed", 0))
            if gp <= 0:
                continue

            pos_abbr = (ath.get("position") or {}).get("abbreviation") or "F"
            headshot = (ath.get("headshot") or {}).get("href")
            if not headshot:
                headshot = f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"

            team_abbr = ath.get("teamShortName") or ""
            if not team_abbr and ath.get("teams"):
                team_abbr = (ath["teams"][0] or {}).get("abbreviation", "")

            all_rows.append(
                {
                    "player_id": pid,
                    "full_name": ath.get("displayName") or f"Player {pid}",
                    "position": pos_abbr,
                    "debut_year": safe_int(ath.get("debutYear"), 0) or None,
                    "current_age": safe_int(ath.get("age"), 0) or None,
                    "headshot_url": headshot,
                    "team": team_abbr,
                    "season": season,
                    "gp": gp,
                    "mpg": safe_float(stats.get("avgMinutes")),
                    "minutes": safe_float(stats.get("minutes")),
                    "ppg": safe_float(stats.get("avgPoints")),
                    "rpg": safe_float(stats.get("avgRebounds")),
                    "apg": safe_float(stats.get("avgAssists")),
                    "spg": safe_float(stats.get("avgSteals")),
                    "bpg": safe_float(stats.get("avgBlocks")),
                    "tov": safe_float(stats.get("avgTurnovers")),
                    "pf": safe_float(stats.get("avgFouls")),
                    "fgm": safe_float(stats.get("avgFieldGoalsMade")),
                    "fga": safe_float(stats.get("avgFieldGoalsAttempted")),
                    "fg_pct": safe_float(stats.get("fieldGoalPct")),
                    "fg3m": safe_float(stats.get("avgThreePointFieldGoalsMade")),
                    "fg3a": safe_float(stats.get("avgThreePointFieldGoalsAttempted")),
                    "fg3_pct": safe_float(stats.get("threePointFieldGoalPct")),
                    "ftm": safe_float(stats.get("avgFreeThrowsMade")),
                    "fta": safe_float(stats.get("avgFreeThrowsAttempted")),
                    "ft_pct": safe_float(stats.get("freeThrowPct")),
                    "double_doubles": safe_float(stats.get("doubleDouble")),
                    "triple_doubles": safe_float(stats.get("tripleDouble")),
                }
            )
        page += 1
    return all_rows


def derive_metrics_and_insert(
    conn,
    season_rows: List[dict],
    bio_map: Dict[str, dict],
) -> None:
    """Upsert players and raw + derived player_seasons rows for given seasons."""
    existing_bio: Dict[str, dict] = {}
    for r in conn.execute(
        "SELECT player_id, birth_year, birth_month, height_in, weight_lbs, draft_info, headshot_url, enriched FROM players"
    ).fetchall():
        existing_bio[r["player_id"]] = dict(r)

    player_upserts: Dict[str, dict] = {}
    ps_tuples: List[tuple] = []

    for row in season_rows:
        pid = row["player_id"]
        season = row["season"]
        b_api = bio_map.get(pid, {})
        b_db = existing_bio.get(pid, {})

        byear = b_api.get("birth_year") or b_db.get("birth_year")
        bmonth = b_api.get("birth_month") or b_db.get("birth_month")
        height_in = b_api.get("height_in") or b_db.get("height_in")
        weight_lbs = b_api.get("weight_lbs") or b_db.get("weight_lbs")
        pos_group = classify_pos_group(row["position"], height_in)

        age = compute_season_age(
            season, row["current_age"], row["debut_year"], byear, bmonth
        )
        debut_yr = row["debut_year"]
        experience = (
            max(1, season - debut_yr + 1)
            if debut_yr and 1975 <= debut_yr <= season
            else 1
        )

        # Ensure minutes consistency
        minutes = row["minutes"]
        if minutes <= 0 and row["mpg"] > 0:
            minutes = row["mpg"] * row["gp"]
        mpg = row["mpg"]
        if mpg <= 0 and row["gp"] > 0:
            mpg = minutes / row["gp"]

        fga = max(0.0, row["fga"])
        fta = max(0.0, row["fta"])
        fg3a = max(0.0, row["fg3a"])
        tsa = fga + 0.44 * fta

        ts_pct = clamp(row["ppg"] / (2.0 * tsa), 0.25, 0.85) if tsa > 0.25 else 0.50
        efg_pct = (
            clamp((row["fgm"] + 0.5 * row["fg3m"]) / fga, 0.20, 0.85)
            if fga > 0.25
            else 0.48
        )
        three_par = clamp(fg3a / fga, 0.0, 0.95) if fga > 0.25 else 0.0
        ftr = clamp(fta / fga, 0.0, 1.50) if fga > 0.25 else 0.0
        ast_tov = (
            clamp(row["apg"] / max(row["tov"], 0.35), 0.0, 8.0)
            if row["apg"] > 0
            else 0.0
        )

        scale36 = 36.0 / max(mpg, 4.0)
        pts36 = clamp(row["ppg"] * scale36, 0.0, 50.0)
        reb36 = clamp(row["rpg"] * scale36, 0.0, 26.0)
        ast36 = clamp(row["apg"] * scale36, 0.0, 18.0)
        stl36 = clamp(row["spg"] * scale36, 0.0, 5.5)
        blk36 = clamp(row["bpg"] * scale36, 0.0, 7.5)
        tov36 = clamp(row["tov"] * scale36, 0.0, 8.5)

        # Possession-share usage proxy per 36 (league avg ~ 20.0)
        usg_proxy = clamp(
            ((fga + 0.44 * fta + row["tov"]) * scale36) * 0.95, 5.0, 42.0
        )

        # Hollinger Game Score proxy
        gmsc = (
            row["ppg"]
            + 0.4 * row["fgm"]
            - 0.7 * fga
            - 0.4 * max(0.0, fta - row["ftm"])
            + 0.5 * row["rpg"]
            + row["spg"]
            + 0.7 * row["apg"]
            + 0.7 * row["bpg"]
            - 0.4 * row["pf"]
            - row["tov"]
        )

        # Store placeholder rts_pct & impact_score (computed accurately after season baselines)
        ps_tuples.append(
            (
                pid,
                season,
                row["team"],
                age,
                experience,
                row["gp"],
                round(mpg, 2),
                round(minutes, 1),
                round(row["ppg"], 2),
                round(row["rpg"], 2),
                round(row["apg"], 2),
                round(row["spg"], 2),
                round(row["bpg"], 2),
                round(row["tov"], 2),
                round(row["pf"], 2),
                round(row["fgm"], 2),
                round(fga, 2),
                round(row["fg_pct"], 2),
                round(row["fg3m"], 2),
                round(fg3a, 2),
                round(row["fg3_pct"], 2),
                round(row["ftm"], 2),
                round(fta, 2),
                round(row["ft_pct"], 2),
                round(row["double_doubles"], 1),
                round(row["triple_doubles"], 1),
                round(ts_pct, 4),
                round(efg_pct, 4),
                0.0,  # rts_pct
                round(three_par, 4),
                round(ftr, 4),
                round(ast_tov, 3),
                round(pts36, 2),
                round(reb36, 2),
                round(ast36, 2),
                round(stl36, 2),
                round(blk36, 2),
                round(tov36, 2),
                round(usg_proxy, 2),
                round(gmsc, 2),
                0.0,  # impact_score
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,  # z-scores
            )
        )

        prev = player_upserts.get(pid)
        if prev is None or season >= prev["latest_season"]:
            player_upserts[pid] = {
                "player_id": pid,
                "full_name": row["full_name"],
                "position": row["position"],
                "pos_group": pos_group,
                "debut_year": debut_yr,
                "birth_year": byear,
                "birth_month": bmonth,
                "height_in": height_in,
                "weight_lbs": weight_lbs,
                "draft_info": b_db.get("draft_info"),
                "headshot_url": row["headshot_url"] or b_db.get("headshot_url"),
                "latest_team": row["team"],
                "latest_season": season,
                "enriched": b_db.get("enriched", 0),
            }

    conn.executemany(
        """
        INSERT INTO players (
            player_id, full_name, position, pos_group, debut_year,
            birth_year, birth_month, height_in, weight_lbs, draft_info,
            headshot_url, latest_team, latest_season, enriched
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(player_id) DO UPDATE SET
            full_name = excluded.full_name,
            position = excluded.position,
            pos_group = excluded.pos_group,
            debut_year = COALESCE(excluded.debut_year, players.debut_year),
            birth_year = COALESCE(excluded.birth_year, players.birth_year),
            birth_month = COALESCE(excluded.birth_month, players.birth_month),
            height_in = COALESCE(excluded.height_in, players.height_in),
            weight_lbs = COALESCE(excluded.weight_lbs, players.weight_lbs),
            headshot_url = COALESCE(excluded.headshot_url, players.headshot_url),
            latest_team = CASE WHEN excluded.latest_season >= players.latest_season THEN excluded.latest_team ELSE players.latest_team END,
            latest_season = MAX(excluded.latest_season, players.latest_season)
        """,
        [
            (
                p["player_id"], p["full_name"], p["position"], p["pos_group"],
                p["debut_year"], p["birth_year"], p["birth_month"],
                p["height_in"], p["weight_lbs"], p["draft_info"],
                p["headshot_url"], p["latest_team"], p["latest_season"],
                p["enriched"],
            )
            for p in player_upserts.values()
        ],
    )

    conn.executemany(
        """
        INSERT OR REPLACE INTO player_seasons (
            player_id, season, team, age, experience, gp, mpg, minutes,
            ppg, rpg, apg, spg, bpg, tov, pf,
            fgm, fga, fg_pct, fg3m, fg3a, fg3_pct, ftm, fta, ft_pct,
            double_doubles, triple_doubles,
            ts_pct, efg_pct, rts_pct, three_par, ftr, ast_tov,
            pts36, reb36, ast36, stl36, blk36, tov36, usg_proxy, gmsc, impact_score,
            z_pts36, z_reb36, z_ast36, z_stl36, z_blk36, z_tov36,
            z_rts, z_three_par, z_ftr, z_usg
        ) VALUES (
            ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
        )
        """,
        ps_tuples,
    )
    conn.commit()


def _percentile_against_ref(values: np.ndarray, ref_values: np.ndarray) -> np.ndarray:
    """Map values to 4..98 percentile scores strictly against a reference distribution (Stable Starters)."""
    if len(ref_values) <= 1:
        return np.full(len(values), 50.0)
    ref_sorted = np.sort(ref_values)
    ref_pcts = np.linspace(4.0, 98.0, len(ref_sorted))
    return np.clip(np.interp(values, ref_sorted, ref_pcts), 4.0, 98.0)


def _assign_archetype(dna: Dict[str, float], pos_group: str) -> Tuple[str, str]:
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

    # Interior & Big archetypes first when clear frontcourt profile
    if pos_group == "B" and pm >= 75 and reb >= 68:
        return "Playmaking Interior Hub", "策应型全能内线中枢"
    if rim >= 80 and reb >= 72 and tp >= 55:
        return "Stretch Rim-Protecting Big", "空间型护框内线"
    if rim >= 78 and reb >= 68 and ob < 60:
        return "Paint Anchor & Rim Protector", "禁区守护神 / 护框中锋"

    # Guard / Playmaker archetypes (distinct Floor General vs Heliocentric Scorer)
    if pm >= 82 and ob >= 72 and sg < 82 and pd >= 60:
        return "Two-Way Floor General", "攻防兼备指挥官后卫"
    if pm >= 82 and ob >= 70 and sg < 82:
        return "Pass-First Floor General", "组织型球场大脑"
    if ob >= 78 and pm >= 75 and sg >= 80:
        return "Heliocentric Offensive Engine", "持球大核 / 进攻发起引擎"

    # Shooting / Off-ball archetypes (clearly separates Klay/3&D from pull-up guards)
    if tp >= 78 and ob < 58 and pd >= 58:
        return "3-and-D Perimeter Wing", "3D 顶级侧翼防守射手"
    if tp >= 78 and ob < 62:
        return "Movement Catch-and-Shoot Specialist", "无球跑位空间射手"
    if tp >= 78 and ob >= 68 and sg >= 75:
        return "Pull-Up Sharpshooting Creator", "持投三分射手 / 进攻核心"

    # Two-way & Slashing Wings
    two_way = (pd >= 68 or rim >= 68) and (sg >= 62 or tp >= 65)
    if two_way and rp >= 64 and sg >= 68:
        return "Two-Way Slashing Playmaker", "攻防一体冲击型侧翼"
    if two_way and pos_group == "G":
        return "Two-Way Combo Guard", "攻防兼备双能卫"
    if two_way:
        return "Two-Way Versatile Forward", "攻防一体全能锋线"

    if sg >= 78 and rp >= 70:
        return "Three-Level Slasher & Scorer", "三威胁突破得分手"
    if sg >= 80:
        return "Primary Shot-Making Scorer", "顶级单打得分手"
    if pace >= 76 and pm >= 58 and reb >= 55:
        return "All-Around Versatile Connector", "全能型转换枢纽"
    if reb >= 75 and ef >= 62:
        return "High-Motor Glass & Paint Finisher", "高效率蓝领终结者"
    if pd >= 76:
        return "Perimeter Stopper & Energy Wing", "外线大锁 / 能量型拼图"
    return "Balanced Two-Way Rotation Starter", "均衡型团队首发球员"


def recompute_baselines_starters_and_dna(conn) -> None:
    """Recompute per-season league baselines, z-scores, impact_score, starter flags, and 10D DNA."""
    seasons = [
        r["season"]
        for r in conn.execute("SELECT DISTINCT season FROM player_seasons ORDER BY season").fetchall()
    ]

    metrics_cols = [
        ("ts_pct", "avg_ts", "std_ts"),
        ("pts36", "avg_pts36", "std_pts36"),
        ("reb36", "avg_reb36", "std_reb36"),
        ("ast36", "avg_ast36", "std_ast36"),
        ("stl36", "avg_stl36", "std_stl36"),
        ("blk36", "avg_blk36", "std_blk36"),
        ("tov36", "avg_tov36", "std_tov36"),
        ("three_par", "avg_three_par", "std_three_par"),
        ("ftr", "avg_ftr", "std_ftr"),
        ("usg_proxy", "avg_usg", "std_usg"),
    ]

    for season in seasons:
        rows = conn.execute(
            "SELECT * FROM player_seasons WHERE season = ?", (season,)
        ).fetchall()
        if not rows:
            continue

        # Weight league averages by players with meaningful minutes (mpg >= 10, gp >= 10 or early current season)
        min_gp = 5 if season == CURRENT_SEASON else 12
        qual = [r for r in rows if r["minutes"] >= 150 and r["gp"] >= min_gp]
        if len(qual) < 40:
            qual = rows

        base: Dict[str, float] = {}
        weights = np.array([max(1.0, float(r["minutes"])) for r in qual], dtype=float)
        w_sum = float(np.sum(weights))

        for src, avg_col, std_col in metrics_cols:
            arr = np.array([safe_float(r[src]) for r in qual], dtype=float)
            mean = float(np.sum(arr * weights) / w_sum)
            var = float(np.sum(weights * (arr - mean) ** 2) / w_sum)
            std = max(0.02 if "pct" in src else 0.25, math.sqrt(max(0.0, var)))
            base[avg_col] = mean
            base[std_col] = std

        conn.execute(
            """
            INSERT OR REPLACE INTO season_baselines (
                season, avg_ts, std_ts, avg_pts36, std_pts36, avg_reb36, std_reb36,
                avg_ast36, std_ast36, avg_stl36, std_stl36, avg_blk36, std_blk36,
                avg_tov36, std_tov36, avg_three_par, std_three_par, avg_ftr, std_ftr,
                avg_usg, std_usg
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                season,
                round(base["avg_ts"], 4), round(base["std_ts"], 4),
                round(base["avg_pts36"], 3), round(base["std_pts36"], 3),
                round(base["avg_reb36"], 3), round(base["std_reb36"], 3),
                round(base["avg_ast36"], 3), round(base["std_ast36"], 3),
                round(base["avg_stl36"], 3), round(base["std_stl36"], 3),
                round(base["avg_blk36"], 3), round(base["std_blk36"], 3),
                round(base["avg_tov36"], 3), round(base["std_tov36"], 3),
                round(base["avg_three_par"], 4), round(base["std_three_par"], 4),
                round(base["avg_ftr"], 4), round(base["std_ftr"], 4),
                round(base["avg_usg"], 3), round(base["std_usg"], 3),
            ),
        )

        updates = []
        for r in rows:
            rts = r["ts_pct"] - base["avg_ts"]
            z_pts = clamp((r["pts36"] - base["avg_pts36"]) / base["std_pts36"], -3.5, 4.0)
            z_reb = clamp((r["reb36"] - base["avg_reb36"]) / base["std_reb36"], -3.5, 4.0)
            z_ast = clamp((r["ast36"] - base["avg_ast36"]) / base["std_ast36"], -3.5, 4.0)
            z_stl = clamp((r["stl36"] - base["avg_stl36"]) / base["std_stl36"], -3.5, 4.0)
            z_blk = clamp((r["blk36"] - base["avg_blk36"]) / base["std_blk36"], -3.5, 4.0)
            z_tov = clamp((r["tov36"] - base["avg_tov36"]) / base["std_tov36"], -3.5, 4.0)
            z_rts = clamp(rts / base["std_ts"], -3.5, 4.0)
            z_3par = clamp((r["three_par"] - base["avg_three_par"]) / base["std_three_par"], -3.5, 4.0)
            z_ftr = clamp((r["ftr"] - base["avg_ftr"]) / base["std_ftr"], -3.5, 4.0)
            z_usg = clamp((r["usg_proxy"] - base["avg_usg"]) / base["std_usg"], -3.5, 4.0)

            # Standardized Box Impact Index calibrated to BPM scale:
            # ~0.0 = league avg starter, +4.5 = All-Star, +7.5 = MVP/All-NBA, -2.5 = fringe
            raw_impact = (
                1.65 * z_pts
                + 1.15 * z_rts
                + 1.05 * z_ast
                + 0.65 * z_reb
                + 0.72 * z_stl
                + 0.58 * z_blk
                - 0.75 * z_tov
                + 0.14 * (r["mpg"] - 22.0)
                + 0.08 * min(10.0, r["double_doubles"] * 0.25)
                + 0.22 * min(6.0, r["triple_doubles"] * 0.6)
            )
            # Apply gentle small-sample shrinkage to impact_score so 3-minute cup-of-coffee guys don't spike
            sample_w = r["minutes"] / (r["minutes"] + 240.0)
            impact = clamp(raw_impact * sample_w + (-2.0) * (1.0 - sample_w), -6.5, 11.5)

            updates.append(
                (
                    round(rts, 4),
                    round(impact, 3),
                    round(z_pts, 3),
                    round(z_reb, 3),
                    round(z_ast, 3),
                    round(z_stl, 3),
                    round(z_blk, 3),
                    round(z_tov, 3),
                    round(z_rts, 3),
                    round(z_3par, 3),
                    round(z_ftr, 3),
                    round(z_usg, 3),
                    r["player_id"],
                    season,
                )
            )

        conn.executemany(
            """
            UPDATE player_seasons
            SET rts_pct = ?, impact_score = ?,
                z_pts36 = ?, z_reb36 = ?, z_ast36 = ?, z_stl36 = ?, z_blk36 = ?,
                z_tov36 = ?, z_rts = ?, z_three_par = ?, z_ftr = ?, z_usg = ?
            WHERE player_id = ? AND season = ?
            """,
            updates,
        )

    conn.commit()

    # Update Stable Starter flags & career minutes on players table
    conn.execute("UPDATE players SET starter_seasons_hist = 0, is_stable_starter = 0, is_active_starter = 0, career_minutes = 0")
    stats_agg = conn.execute(
        """
        SELECT
            player_id,
            SUM(minutes) AS career_min,
            SUM(CASE WHEN mpg >= 26.0 AND gp >= 45 THEN 1 ELSE 0 END) AS hist_starters,
            MAX(CASE WHEN season = ? THEN mpg ELSE 0 END) AS curr_mpg,
            MAX(CASE WHEN season = ? THEN gp ELSE 0 END) AS curr_gp,
            MAX(season) AS max_season
        FROM player_seasons
        GROUP BY player_id
        """,
        (CURRENT_SEASON, CURRENT_SEASON),
    ).fetchall()

    flag_updates = []
    for r in stats_agg:
        hist_s = int(r["hist_starters"] or 0)
        is_stable = 1 if hist_s >= 2 else 0
        is_curr = int(r["max_season"] or 0) == CURRENT_SEASON
        is_active_starter = 1 if (is_curr and (hist_s >= 2 or (r["curr_mpg"] >= 26.0 and r["curr_gp"] >= 15))) else 0
        flag_updates.append((round(float(r["career_min"] or 0.0), 1), hist_s, is_stable, is_active_starter, r["player_id"]))

    conn.executemany(
        """
        UPDATE players
        SET career_minutes = ?, starter_seasons_hist = ?, is_stable_starter = ?, is_active_starter = ?
        WHERE player_id = ?
        """,
        flag_updates,
    )
    conn.commit()

    # Compute 10D Playstyle DNA vectors (calibrated across meaningful NBA players)
    players = conn.execute(
        "SELECT player_id, pos_group, career_minutes, is_active_starter, is_stable_starter FROM players WHERE career_minutes >= 120"
    ).fetchall()

    raw_dna_rows = []
    for p in players:
        pid = p["player_id"]
        seasons_p = conn.execute(
            """
            SELECT * FROM player_seasons
            WHERE player_id = ? AND (minutes >= 180 OR season = ?)
            ORDER BY impact_score DESC, minutes DESC
            """,
            (pid, CURRENT_SEASON),
        ).fetchall()
        if not seasons_p:
            continue

        # Take up to top 3 prime seasons (weighted by minutes) for stable playstyle identity
        prime = seasons_p[:3]
        w = np.array([max(50.0, float(s["minutes"])) for s in prime], dtype=float)
        w = w / np.sum(w)

        def wavg(col: str) -> float:
            return float(np.sum([float(s[col]) * wi for s, wi in zip(prime, w)]))

        z_pts = wavg("z_pts36")
        z_reb = wavg("z_reb36")
        z_ast = wavg("z_ast36")
        z_stl = wavg("z_stl36")
        z_blk = wavg("z_blk36")
        z_tov = wavg("z_tov36")
        z_rts = wavg("z_rts")
        z_3par = wavg("z_three_par")
        z_ftr = wavg("z_ftr")
        z_usg = wavg("z_usg")
        fg3_pct = wavg("fg3_pct")
        ast_tov = wavg("ast_tov")
        impact = wavg("impact_score")
        mpg = wavg("mpg")
        dd = wavg("double_doubles")
        td = wavg("triple_doubles")
        gp_avg = max(1.0, wavg("gp"))

        # Dimension raw composite signals — cleanly decoupled from raw minutes / bench inflation
        ppg_val = wavg("ppg")
        scoring_gravity = 0.48 * z_pts + 0.30 * z_usg + 0.22 * clamp((ppg_val - 14.0) / 7.0, -2.5, 3.0)
        three_pt_spacing = 0.72 * z_3par + 0.28 * clamp((fg3_pct - 34.0) / 6.0, -2.5, 2.5)
        rim_pressure = 0.58 * z_ftr + 0.42 * (z_pts - 0.65 * z_3par)
        playmaking_vision = 0.70 * z_ast + 0.30 * clamp((ast_tov - 1.9) / 1.0, -2.5, 3.0)
        efficiency_discipline = 0.68 * z_rts - 0.32 * z_tov
        # On-ball creation focuses on ball-handling initiation (AST + TOV + non-spot-up USG)
        on_ball_creation = 0.48 * z_ast + 0.28 * z_tov + 0.24 * (z_usg - 0.80 * z_3par)
        perimeter_defense = 0.88 * z_stl + (0.28 if p["pos_group"] in ("G", "W") else -0.25)
        rim_protection = 0.92 * z_blk + 0.14 * z_reb
        rebounding_physicality = 0.82 * z_reb + 0.18 * clamp(dd / gp_avg * 3.5, 0.0, 3.0)

        # True multi-category versatility (stat spread entropy across PTS/REB/AST/STL/BLK, no raw MPG leak!)
        v_cats = np.array([
            clamp(z_pts, -1.5, 2.2),
            clamp(z_reb, -1.5, 2.2),
            clamp(z_ast, -1.5, 2.2),
            clamp(z_stl, -1.5, 2.2),
            clamp(z_blk, -1.5, 2.2),
        ])
        positive_dims = float(np.sum(v_cats > 0.15))
        balance = float(np.mean(v_cats) - 0.42 * np.std(v_cats))
        pace_versatility = 0.52 * balance + 0.26 * (positive_dims - 2.2) + 0.22 * clamp(td * 0.45, 0.0, 2.5)

        pos_score = {"G": 15.0, "W": 50.0, "B": 85.0}.get(p["pos_group"], 50.0)
        pos_score = clamp(pos_score + 8.0 * (z_reb + z_blk - z_ast - 0.5 * z_3par) / 3.0, 0.0, 100.0)

        yrs = sorted([int(s["season"]) for s in prime])
        prime_years = f"{yrs[0] - 1}-{str(yrs[0])[-2:]}" if len(yrs) == 1 else f"{yrs[0] - 1}–{str(yrs[-1])[-2:]}"

        raw_dna_rows.append(
            {
                "player_id": pid,
                "pos_group": p["pos_group"],
                "is_starter_ref": bool(p["is_stable_starter"] or p["is_active_starter"]),
                "pos_score": round(pos_score, 1),
                "prime_ppg": round(wavg("ppg"), 1),
                "prime_rpg": round(wavg("rpg"), 1),
                "prime_apg": round(wavg("apg"), 1),
                "prime_spg": round(wavg("spg"), 1),
                "prime_bpg": round(wavg("bpg"), 1),
                "prime_ts": round(wavg("ts_pct") * 100.0, 1),
                "prime_years": prime_years,
                "raw": [
                    scoring_gravity,
                    three_pt_spacing,
                    rim_pressure,
                    playmaking_vision,
                    efficiency_discipline,
                    on_ball_creation,
                    perimeter_defense,
                    rim_protection,
                    rebounding_physicality,
                    pace_versatility,
                ],
            }
        )

    if not raw_dna_rows:
        return

    mat = np.array([r["raw"] for r in raw_dna_rows], dtype=float)
    starter_mask = np.array([r["is_starter_ref"] for r in raw_dna_rows], dtype=bool)
    ref_mat = mat[starter_mask] if int(np.sum(starter_mask)) >= 50 else mat
    pct_mat = np.column_stack([_percentile_against_ref(mat[:, j], ref_mat[:, j]) for j in range(mat.shape[1])])

    conn.execute("DELETE FROM player_dna")
    dna_inserts = []
    for i, r in enumerate(raw_dna_rows):
        vals = [round(float(pct_mat[i, j]), 1) for j in range(10)]
        dna_map = dict(zip(DNA_DIMS, vals))
        arch_en, arch_zh = _assign_archetype(dna_map, r["pos_group"])
        dna_inserts.append(
            (
                r["player_id"],
                *vals,
                arch_en,
                arch_zh,
                r["pos_score"],
                r["prime_ppg"],
                r["prime_rpg"],
                r["prime_apg"],
                r["prime_spg"],
                r["prime_bpg"],
                r["prime_ts"],
                r["prime_years"],
            )
        )

    conn.executemany(
        """
        INSERT INTO player_dna (
            player_id,
            scoring_gravity, three_pt_spacing, rim_pressure, playmaking_vision,
            efficiency_discipline, on_ball_creation, perimeter_defense,
            rim_protection, rebounding_physicality, pace_versatility,
            archetype_en, archetype_zh, pos_score,
            prime_ppg, prime_rpg, prime_apg, prime_spg, prime_bpg, prime_ts, prime_years
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        dna_inserts,
    )
    set_meta(conn, "last_sync_utc", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    set_meta(conn, "seasons_min", str(min(seasons)))
    set_meta(conn, "seasons_max", str(max(seasons)))
    conn.commit()


def run_ingestion(current_only: bool = False, db_path: Optional[Path] = None) -> dict:
    init_db(db_path)
    conn = get_connection(db_path)
    seasons_to_fetch = [CURRENT_SEASON] if current_only else list(range(START_SEASON, CURRENT_SEASON + 1))
    total_fetched = 0

    try:
        with httpx.Client() as client:
            print(f"[ingest] Fetching bulk biometrics...")
            bio_map = fetch_bulk_biometrics(client)
            print(f"[ingest] Got biometrics for {len(bio_map)} players.")

            for season in seasons_to_fetch:
                rows = fetch_season_players(client, season)
                derive_metrics_and_insert(conn, rows, bio_map)
                total_fetched += len(rows)
                print(f"[ingest] Season {season - 1}-{str(season)[-2:]}: {len(rows)} players")

        print("[ingest] Recomputing era baselines, starter flags, and 10D Playstyle DNA...")
        recompute_baselines_starters_and_dna(conn)

        # Pre-enrich featured players so key demos have exact height/weight/draft immediately
        for pid in FEATURED_PLAYER_IDS:
            row = conn.execute(
                "SELECT enriched FROM players WHERE player_id = ?", (pid,)
            ).fetchone()
            if row and not row["enriched"]:
                enrich_player_profile(pid, conn)

        summary = {
            "seasons_fetched": len(seasons_to_fetch),
            "rows_fetched": total_fetched,
            "total_player_seasons": conn.execute("SELECT COUNT(*) FROM player_seasons").fetchone()[0],
            "total_players": conn.execute("SELECT COUNT(*) FROM players").fetchone()[0],
            "stable_starters": conn.execute("SELECT COUNT(*) FROM players WHERE is_stable_starter = 1").fetchone()[0],
            "active_starters": conn.execute("SELECT COUNT(*) FROM players WHERE is_active_starter = 1").fetchone()[0],
            "dna_profiles": conn.execute("SELECT COUNT(*) FROM player_dna").fetchone()[0],
        }
        print(f"[ingest] DONE: {summary}")
        return summary
    finally:
        conn.close()


def refresh_current_season(db_path: Optional[Path] = None) -> dict:
    return run_ingestion(current_only=True, db_path=db_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest NBA player stats (2000-01 to 2026-27).")
    parser.add_argument("--current-only", action="store_true", help="Only refresh the current 2026-27 season.")
    args = parser.parse_args()
    run_ingestion(current_only=args.current_only)
