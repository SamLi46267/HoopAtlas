"""1990–91 through 1999–00. Source: www.databaseBasketball.com via Persistfolio."""
from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import sys
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import DB_PATH, SCHEMA_PATH
from data.ingest import derive_metrics_and_insert, recompute_baselines_starters_and_dna

ARCHIVE = ROOT / "data/omnicourt.sqlite"
FRONTEND = ROOT.parent / "frontend"
BASE = "https://www.persistfolio.com/datasets/nba-careers-eras/downloads/"
VERSION = "nba-careers-eras-2026-12-r1"
CROSSWALK = "https://raw.githubusercontent.com/djblechn-su/nba-player-team-ids/master/NBA_Player_IDs.csv"
LOCAL_IDS = {
    "ABDULMA01": "1", "ARTESRO01": "25", "BOGUEMU01": "73", "JOHNSLA01": "392",
    "NESTERA01": "598", "RADOJAL01": "683", "ROBINCL02": "714", "SMITHCH03": "1042",
}
REFERENCE_IDS = {
    "ANDERCA01": "andergr01", "CUNNIWI01": "cunniwi01", "DANILPR01": "danilsa01",
    "DJORDAL01": "djordal01", "DREILGR01": "dreilgr01", "ESPOSVI01": "esposvi01",
    "JACKSRA02": "jacksra02", "JOHNSED03": "johnsed03", "ROBINCL01": "robincl01",
    "SCHINDU01": "schindw01", "SHACKCH01": "shackch01", "VRANKST01": "vrankst01",
    "WILLIMI01": "willimi02", "WILLODE01": "willode01", "WINGFDO01": "wingfdo01",
    "WYDNEAJ01": "wyndeaj01", "SMITHCH01": "smithch01",
}


def normalize(name):
    clean = re.sub(r" (Jr\.?|Sr\.?|III|IV|II)$", "", name.strip())
    return re.sub("[^a-z]", "", unicodedata.normalize("NFKD", clean).lower())


def get_bytes(client, url):
    response = client.get(url)
    response.raise_for_status()
    return response.content


def crosswalk(client):
    lookup = defaultdict(dict)
    content = get_bytes(client, CROSSWALK).decode("utf-8-sig", errors="replace")
    refs = {}
    for row in csv.DictReader(io.StringIO(content)):
        ref = row["BBRefID"]
        if not row["NBAID"].isdigit() or not re.fullmatch(r"[a-z0-9]+", ref) or ref == "NA":
            continue
        refs[ref] = row
        for label in ("BBRefName", "NBAName"):
            lookup[normalize(row[label])][ref] = row
    return refs, lookup


def build_history():
    catalog = json.loads((FRONTEND / "src/components/nbaHeadshots.json").read_text(encoding="utf8"))
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        archive = zipfile.ZipFile(io.BytesIO(get_bytes(client, f"{BASE}{VERSION}/{VERSION}.zip")))
        refs, names = crosswalk(client)

    def read(table):
        with archive.open(f"{VERSION}/data/{table}.csv") as stream:
            yield from csv.DictReader(io.TextIOWrapper(stream, encoding="utf8"))

    rows = [row for row in read("player_seasons") if 1990 <= int(row["season"]) <= 1999]
    keys = {row["player_id"] for row in rows}
    people = {row["player_id"]: row for row in read("players") if row["player_id"] in keys}
    local = defaultdict(list)
    raw = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    for pid, name, year in raw.execute(
        "SELECT player_id, full_name, min(season) FROM players JOIN player_seasons USING(player_id) GROUP BY player_id"
    ):
        local[normalize(name)].append((pid, year))
    raw.close()
    links, photos, bios, identities = {}, {}, {}, {}
    for key, person in people.items():
        name = f"{person['first_name']} {person['last_name']}"
        matches = [pid for pid, year in local[normalize(name)] if year <= int(person["last_season"]) + 1]
        if key in LOCAL_IDS:
            pid = LOCAL_IDS[key]
        elif int(person["last_season"]) >= 2000 and key != "SMITHCH01":
            if len(matches) != 1:
                raise ValueError(f"Ambiguous crossover {key}")
            pid = matches[0]
        else:
            candidates = [ref for ref, item in names[normalize(name)].items()
                          if item["BBRefBirthDate"].endswith(person["birth_year"])]
            ref = REFERENCE_IDS.get(key) or (candidates[0] if len(candidates) == 1 else None)
            if not ref or ref not in refs:
                raise ValueError(f"Unresolved identity {key}")
            match = refs[ref]
            pid = f"dbb-{key.lower()}"
            if "�" not in match["BBRefName"]:
                name = match["BBRefName"] if key != "DJORDAL01" else "Aleksandar Đorđević"
            if key == "MURESGH01":
                name = "Gheorghe Mureșan"
            photos[pid] = (ref, int(match["NBAID"]))
        links[key] = pid
        if pid in bios:
            raise ValueError(f"Duplicate identity {key}")
        bios[pid] = {field: float(person[source]) if person[source] else None for field, source in
                     (("birth_year","birth_year"), ("birth_month","birth_month"),
                      ("height_in","height_in"), ("weight_lbs","weight_lb"))}
        nba_id = photos[pid][1] if pid in photos else catalog["ids"].get(pid)
        identities[pid] = (key, name, nba_id, photos.get(pid, (None,))[0])

    prepared, ages = [], []
    for row in sorted(rows, key=lambda item: item["season"]):
        key = row["player_id"]
        pid = links[key]
        year = int(row["season"]) + 1
        games = int(row["gp"])
        if not 1 <= games <= 90:
            raise ValueError(f"Invalid sample {pid} {year}")
        def ratio(makes, attempts):
            return 100 * int(row[makes]) / max(int(row[attempts]), 1)
        entry = {field: int(row[source]) / games for field, source in
                 (("ppg","pts"), ("rpg","reb"), ("apg","asts"), ("spg","stl"), ("bpg","blk"),
                  ("tov","turnover"), ("pf","pf"), ("fgm","fgm"), ("fga","fga"),
                  ("fg3m","tpm"), ("fg3a","tpa"), ("ftm","ftm"), ("fta","fta"))}
        prepared.append(dict(entry, player_id=pid, full_name=identities[pid][1], season=year,
                             position={"guard":"G", "forward":"F", "center":"C"}[people[key]["position"]],
                             gp=games, team=row["teams"] if ";" not in row["teams"] else "TOT",
                             minutes=int(row["minutes"]), mpg=int(row["minutes"]) / games,
                             debut_year=max(1991, int(people[key]["first_season"]) + 1), current_age=None,
                             fg_pct=ratio("fgm","fga"), fg3_pct=ratio("tpm","tpa"), ft_pct=ratio("ftm","fta"),
                             double_doubles=0, triple_doubles=0, headshot_url=None))
        ages.append((int(row["age_feb1"]), pid, year))
    scratch = sqlite3.connect(":memory:")
    scratch.row_factory = sqlite3.Row
    scratch.executescript(SCHEMA_PATH.read_text(encoding="utf8"))
    derive_metrics_and_insert(scratch, prepared, bios)
    scratch.executemany("UPDATE player_seasons SET age=? WHERE player_id=? AND season=?", ages)
    recompute_baselines_starters_and_dna(scratch)
    scratch.execute("UPDATE player_seasons SET double_doubles=NULL, triple_doubles=NULL")
    if scratch.execute("SELECT count(*) FROM player_seasons").fetchone()[0] != len(rows):
        raise ValueError("Duplicated archive seasons")
    scratch.execute("ATTACH DATABASE ? AS research", (str(ARCHIVE),))
    with scratch:
        scratch.execute("CREATE TABLE IF NOT EXISTS research.identities "
                        "(player_id TEXT PRIMARY KEY, archive_id TEXT UNIQUE, name TEXT, nba_id INTEGER, photo_id TEXT)")
        scratch.executemany("INSERT OR IGNORE INTO research.identities VALUES (?,?,?,?,?)",
                            [(pid, *record) for pid, record in identities.items()])
        for table in ("players", "player_seasons", "season_baselines", "player_dna"):
            where = " WHERE player_id LIKE 'dbb-%'" if table in ("players", "player_dna") else ""
            scratch.execute(f"CREATE TABLE IF NOT EXISTS research.{table} AS SELECT * FROM main.{table}{where}")
        scratch.executemany("UPDATE research.players SET full_name=? WHERE player_id=? AND full_name LIKE '%�%'",
                            [(value[1], pid) for pid, value in identities.items()])
        scratch.execute("UPDATE research.players SET full_name=? WHERE player_id=? AND full_name LIKE '%?%'",
                        ("Gheorghe Mureșan", "dbb-muresgh01"))
        scratch.executemany("UPDATE research.identities SET name=? WHERE player_id=? AND (name LIKE '%�%' OR name LIKE '%?%')",
                            [(value[1], pid) for pid, value in identities.items()])
    scratch.close()
    print(f"{len(rows)} seasons, {len(people)} players, {len(photos)} new profiles", flush=True)


if __name__ == "__main__":
    build_history()
