"""Read-only, season-bounded HoopAtlas research views and measured profile data."""
import json
from contextlib import closing
from pathlib import Path

from data.db import DATA_DIR, get_connection

RESEARCH = DATA_DIR / "omnicourt.sqlite"
FIRST = 1991
COMPLETE = 2026
CURRENT = 2027
ZONES = ("rim", "paint", "mid", "corner", "arc")
MOVES = ("fade", "pullup", "stepback", "hook")
FAMILIES = {"advanced": "advanced_games", "shots": "attempts", "speed": "speed_games",
            "drives": "drive_games", "post": "post_plays", "hustle": "hustle_games"}


def research_connection():
    conn = get_connection()
    try:
        if RESEARCH.is_file():
            conn.execute("ATTACH DATABASE ? AS research", (str(RESEARCH),))
            tables = {row[0] for row in conn.execute("SELECT name FROM research.sqlite_master WHERE type='table'")}
            for table in ("players", "player_seasons", "player_dna", "season_baselines"):
                if table not in tables:
                    continue
                columns = ", ".join(row["name"] for row in conn.execute(f"PRAGMA main.table_info({table})"))
                primary = f" WHERE season BETWEEN 2001 AND {CURRENT}" if "season" in table else ""
                archive = f" WHERE season BETWEEN {FIRST} AND 2000" if "season" in table else ""
                conn.execute(f"CREATE TEMP VIEW {table} AS SELECT {columns} FROM main.{table}{primary}"
                             f" UNION ALL SELECT {columns} FROM research.{table}{archive}")
        conn.execute("PRAGMA query_only=ON")
        return conn
    except Exception:
        conn.close()
        raise


def valid_snapshot(row, stats):
    if not stats or not FIRST <= row["season"] <= CURRENT:
        return {}
    tolerance = 2 if row["season"] == CURRENT else 1
    if abs(stats.get("advanced_games", row["gp"]) - row["gp"]) > tolerance:
        return {}
    attempts = stats.get("attempts")
    if attempts and abs(row["fga"] * row["gp"] - attempts) > max(6, attempts * 0.06):
        return {}
    return stats


def load_snapshots(conn, histories):
    catalog = Path(__file__).resolve().parents[2] / "frontend/src/components/nbaHeadshots.json"
    ids = json.loads(catalog.read_text(encoding="utf8"))["ids"]
    ids.update(dict(conn.execute("SELECT player_id,nba_id FROM research.identities WHERE nba_id IS NOT NULL")))
    reverse = {nba: pid for pid, nba in ids.items()}
    if len(reverse) != len(ids):
        raise ValueError("Duplicate NBA player mapping")
    seasons = {(pid, row["season"]): row for pid, rows in histories.items() for row in rows}
    verified = {}
    for year, nba, payload in conn.execute("SELECT season,nba_id,stats FROM research.snapshots"):
        key = reverse.get(nba), year
        if key in seasons and (stats := valid_snapshot(seasons[key], json.loads(payload))):
            verified[key] = stats
    return ids, verified


def profiles(pid, history, nba_id):
    if not nba_id or not RESEARCH.is_file():
        return {}
    with closing(research_connection()) as conn:
        stats = {year: json.loads(raw) for year, raw in conn.execute(
            "SELECT season,stats FROM research.snapshots WHERE nba_id=? AND season BETWEEN ? AND ?",
            (nba_id, FIRST, history[-1]["season"]))}
        collected = dict(conn.execute("SELECT season,max(collected) FROM research.sources GROUP BY season"))
    return {row["season"]: {**valid_snapshot(row, stats.get(row["season"])), "collected": collected.get(row["season"])}
            for row in history if row.get("player_id") == pid}
