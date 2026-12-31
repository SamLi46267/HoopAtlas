"""Async concurrent backfill of draft pick, height, weight, and DOB for 2000-2027 NBA players.

Idempotent & resumable — skips already-enriched players in SQLite.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path
from typing import Optional

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import get_connection, init_db
from data.ingest import (
    ESPN_ATHLETE_PROFILE_URL,
    HEADERS,
    classify_pos_group,
    compute_season_age,
    parse_draft_info,
    parse_height_str,
    parse_weight_str,
    recompute_baselines_starters_and_dna,
)


async def fetch_one(
    client: httpx.AsyncClient, sem: asyncio.Semaphore, pid: str
) -> Optional[dict]:
    url = ESPN_ATHLETE_PROFILE_URL.format(player_id=pid)
    async with sem:
        for attempt in range(3):
            try:
                resp = await client.get(url, headers=HEADERS, timeout=15.0)
                if resp.status_code == 404:
                    return {"player_id": pid, "not_found": True}
                if resp.status_code == 429:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                data = resp.json()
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
                return {
                    "player_id": pid,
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
            except Exception:
                await asyncio.sleep(0.5 * (attempt + 1))
    return None


async def enrich_all_async(min_career_minutes: float = 200.0, concurrency: int = 16) -> dict:
    init_db()
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT player_id, position, debut_year
            FROM players
            WHERE (career_minutes >= ? OR latest_season >= 2026)
              AND (enriched = 0 OR (draft_info IS NOT NULL AND draft_pick IS NULL))
            ORDER BY career_minutes DESC
            """,
            (min_career_minutes,),
        ).fetchall()
        targets = [r["player_id"] for r in rows]
        print(f"[enrich] Need to enrich {len(targets)} players (concurrency={concurrency})...")
        if not targets:
            return {"enriched": 0}

        t0 = time.time()
        sem = asyncio.Semaphore(concurrency)
        limits = httpx.Limits(max_connections=concurrency + 4, max_keepalive_connections=concurrency)
        updated = 0
        batch: list = []

        async with httpx.AsyncClient(limits=limits) as client:
            tasks = [fetch_one(client, sem, pid) for pid in targets]
            for idx, coro in enumerate(asyncio.as_completed(tasks), 1):
                res = await coro
                if res:
                    if res.get("not_found"):
                        batch.append((None, None, None, None, None, None, None, None, None, res["player_id"]))
                    else:
                        batch.append(
                            (
                                res["height_in"],
                                res["weight_lbs"],
                                res["draft_info"],
                                res["draft_year"],
                                res["draft_round"],
                                res["draft_pick"],
                                res["headshot_url"],
                                res["birth_year"],
                                res["birth_month"],
                                res["player_id"],
                            )
                        )
                        updated += 1
                if len(batch) >= 100:
                    conn.executemany(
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
                        batch,
                    )
                    conn.commit()
                    batch.clear()
                if idx % 300 == 0 or idx == len(targets):
                    print(f"[enrich] Progress {idx}/{len(targets)} ({time.time() - t0:.1f}s)")

        if batch:
            conn.executemany(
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
                batch,
            )
            conn.commit()

        # Recompute pos_group with newfound heights & refine season ages where DOB is known
        p_rows = conn.execute(
            "SELECT player_id, position, height_in, birth_year, birth_month, debut_year FROM players WHERE birth_year IS NOT NULL OR height_in IS NOT NULL"
        ).fetchall()
        pos_updates = [(classify_pos_group(r["position"], r["height_in"]), r["player_id"]) for r in p_rows]
        conn.executemany("UPDATE players SET pos_group = ? WHERE player_id = ?", pos_updates)

        # Refine exact season_age for players with known birth_year
        dob_players = {r["player_id"]: (r["birth_year"], r["birth_month"], r["debut_year"]) for r in p_rows if r["birth_year"]}
        age_updates = []
        for s in conn.execute("SELECT player_id, season FROM player_seasons").fetchall():
            if s["player_id"] in dob_players:
                by, bm, dy = dob_players[s["player_id"]]
                age = compute_season_age(int(s["season"]), None, dy, by, bm)
                age_updates.append((age, s["player_id"], s["season"]))
        if age_updates:
            conn.executemany("UPDATE player_seasons SET age = ? WHERE player_id = ? AND season = ?", age_updates)
        conn.commit()

        print("[enrich] Recomputing starter-calibrated Playstyle DNA...")
        recompute_baselines_starters_and_dna(conn)

        counts = dict(
            conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN height_in IS NOT NULL THEN 1 ELSE 0 END) AS has_ht,
                    SUM(CASE WHEN draft_pick IS NOT NULL THEN 1 ELSE 0 END) AS has_draft_pick,
                    SUM(CASE WHEN birth_year IS NOT NULL THEN 1 ELSE 0 END) AS has_dob
                FROM players
                """
            ).fetchone()
        )
        print(f"[enrich] DONE in {time.time() - t0:.1f}s: {counts}")
        return counts
    finally:
        conn.close()


if __name__ == "__main__":
    asyncio.run(enrich_all_async())
