"""One-time private research snapshot. Data: NBA.com via SportsDataverse, CC BY 4.0."""
from __future__ import annotations

import json
import math
import sqlite3
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import httpx

ARCHIVE = Path(__file__).with_name("omnicourt.sqlite")
BASE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nba_stats_"
ZONES = {
    "rim": "shot_value = 2 AND shot_distance < 4",
    "paint": "shot_value = 2 AND shot_distance >= 4 AND abs(x_legacy) <= 80 AND y_legacy <= 137.5",
    "mid": "shot_value = 2 AND shot_distance >= 4 AND (abs(x_legacy) > 80 OR y_legacy > 137.5)",
    "corner": "shot_value = 3 AND abs(x_legacy) >= 220 AND y_legacy <= 89.5",
    "arc": "shot_value = 3 AND NOT (abs(x_legacy) >= 220 AND y_legacy <= 89.5)",
}
MOVES = {"fade": "%fadeaway%", "pullup": "%pullup%", "stepback": "%stepback%", "hook": "%hook%"}
LEAGUE = "lower(replace(season_type, ' ', '-')) = 'regular-season'"
TRACK = LEAGUE + " AND lower(per_mode) = 'totals' AND min > 0"
SOURCES = {
    "advanced": (1997, "leaguedash/player_stats_advanced", LEAGUE,
                 "gp AS advanced_games, usg_pct AS usage, ast_pct, reb_pct, pace, def_rating, off_rating, pie"),
    "speed": (2014, "leaguedash/player_tracking_speeddistance", TRACK,
              "gp AS speed_games, avg_speed_off AS speed_off, avg_speed_def AS speed_def, "
              "36 * dist_miles_off / min AS miles_off36, 36 * dist_miles_def / min AS miles_def36"),
    "drives": (2014, "leaguedash/player_tracking_drives", TRACK,
               "gp AS drive_games, 36 * drives / min AS drives36, drive_pf / nullif(drives, 0) AS drive_foul_rate"),
    "post": (2016, "synergy/regular-season_postup_offensive_totals", LEAGUE,
             "poss AS post_plays, poss_pct AS post_share, ppp AS post_ppp"),
    "hustle": (2017, "hustle/leaguehustlestatsplayer_regular-season_totals", TRACK,
               "g AS hustle_games, 36 * deflections / min AS deflections36, "
               "36 * contested_shots / min AS contests36, 36 * loose_balls_recovered / min AS loose36"),
    "shots": (1997, "shots/shots", "", ""),
}


def shot_sql():
    counts = []
    for zone, condition in ZONES.items():
        counts += [f"count(*) FILTER ({condition}) AS {zone}_att",
                   f"count(*) FILTER (({condition}) AND shot_result='Made') AS {zone}_made"]
    for move, pattern in MOVES.items():
        counts.append(f"count(*) FILTER (action LIKE '{pattern}') AS {move}")
    return f"""
        WITH attempts AS (
            SELECT *, lower(replace(replace(sub_type, ' ', ''), '-', '')) AS action
            FROM source WHERE season = ? AND season_type_id = '2'
            AND shot_result IN ('Made','Missed') AND shot_value IN (2,3)
            AND person_id > 0 AND x_legacy IS NOT NULL AND y_legacy IS NOT NULL AND shot_distance >= 0
        )
        SELECT person_id AS player_id, count(*) AS attempts, count(distinct game_id) AS shot_games,
               {', '.join(counts)}
        FROM attempts GROUP BY person_id
    """


def aggregate(engine, filename, family, season):
    engine.read_parquet(filename).create_view("source", replace=True)
    _, _, where, columns = SOURCES[family]
    sql = shot_sql() if family == "shots" else f"SELECT player_id, {columns} FROM source WHERE season = ? AND {where}"
    if family == "advanced":
        sql += " QUALIFY row_number() OVER (PARTITION BY player_id ORDER BY lower(per_mode) = 'totals' DESC, gp DESC) = 1"
    result = engine.execute(sql, [season])
    keys = [col[0] for col in result.description]
    rows = [dict(zip(keys, row)) for row in result.fetchall()]
    if not rows:
        raise ValueError(f"Empty {family} in {season}")
    duplicates = Counter(row["player_id"] for row in rows)
    unsupported = {key for key in MOVES if not any(row.get(key) for row in rows)}
    for row in rows:
        nba_id = row.pop("player_id")
        if not nba_id or duplicates[nba_id] != 1:
            continue
        if family == "shots":
            if sum(row[zone + "_att"] for zone in ZONES) != row["attempts"]:
                raise ValueError("Shot partition does not reconcile")
        yield int(nba_id), {key: round(value, 5) for key, value in row.items()
                            if key not in unsupported and value is not None and math.isfinite(value)}


def download(client, url):
    for attempt in range(3):
        try:
            response = client.get(url)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            if len(response.content) > 12_000_000 or response.content[:4] != b"PAR1":
                raise ValueError("Unexpected Parquet payload")
            return response.content
        except (httpx.HTTPError, ValueError):
            if attempt == 2:
                raise
            time.sleep(2 + attempt)


def prepare():
    engine = duckdb.connect(config={"threads": 1, "memory_limit": "320MB"})
    conn = sqlite3.connect(ARCHIVE)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots (
            season INTEGER CHECK(season BETWEEN 1997 AND 2027), nba_id INTEGER, stats TEXT NOT NULL,
            PRIMARY KEY (season, nba_id)
        ) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS sources (
            season INTEGER, family TEXT, collected TEXT, samples INTEGER, url TEXT,
            PRIMARY KEY (season, family)
        ) WITHOUT ROWID;
    """)
    try:
        with httpx.Client(follow_redirects=True, timeout=60) as client:
            for season in range(2027, 1996, -1):
                completed = {row[0] for row in conn.execute("SELECT family FROM sources WHERE season=?", (season,))}
                stats = defaultdict(dict, {key: json.loads(value) for key, value in conn.execute(
                    "SELECT nba_id, stats FROM snapshots WHERE season=?", (season,))})
                sources = []
                for family, (start, path, _, _) in SOURCES.items():
                    if season < start or family in completed:
                        continue
                    url = f"{BASE}{path}_{season}.parquet"
                    try:
                        payload = download(client, url)
                        if payload is None:
                            print("Unavailable:", season, family, flush=True)
                            continue
                        with tempfile.NamedTemporaryFile(suffix=".parquet", delete_on_close=False) as temp:
                            temp.write(payload)
                            temp.close()
                            rows = dict(aggregate(engine, temp.name, family, season))
                        if not rows:
                            raise ValueError("No unambiguous player records")
                        for nba_id, values in rows.items():
                            stats[nba_id].update(values)
                        sources.append((season, family, datetime.now(timezone.utc).date().isoformat(), len(rows), url))
                    except (httpx.HTTPError, ValueError, duckdb.Error) as exc:
                        print("Skipped:", season, family, type(exc).__name__, str(exc).splitlines()[0][:120], flush=True)
                if sources:
                    with conn:
                        conn.executemany("INSERT OR REPLACE INTO snapshots VALUES (?,?,?)",
                                         [(season, key, json.dumps(values, separators=(",", ":"), allow_nan=False))
                                          for key, values in stats.items()])
                        conn.executemany("INSERT INTO sources VALUES (?,?,?,?,?)", sources)
                    print(season, {row[1]: row[3] for row in sources}, flush=True)
    finally:
        engine.close()
        conn.close()


if __name__ == "__main__":
    prepare()
