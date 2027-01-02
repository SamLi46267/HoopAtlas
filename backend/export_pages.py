"""Export the read-only GitHub Pages edition from a prepared local installation."""
import json
import base64
import gzip
import hashlib
import os
import sys
from contextlib import closing
from pathlib import Path

from fastapi import Response

from api import main
from api.schemas import CustomProspectRequest, WhatIfRequest
from ml.nba_tiers import career_tier
from ml.playstyle import starter_pool
from export_prospect_web import export_prospect_web
from data.research import CURRENT, FIRST, RESEARCH, research_connection
from ml.predictor import BUNDLE_PATH
from ml.omnicourt import ARTIFACT
from ml.features import TARGETS

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = json.loads((ROOT / "frontend/src/api/scenarios.json").read_text(encoding="utf8"))


def career_histories(player_ids):
    careers = {}
    with closing(research_connection()) as conn:
        for row in conn.execute(
            "SELECT player_id, season, age, " + ", ".join(TARGETS)
            + " FROM player_seasons WHERE season >= 1990 ORDER BY player_id, season"
        ):
            if row["player_id"] in player_ids:
                careers.setdefault(row["player_id"], []).append({key: row[key] for key in ("season", "age", *TARGETS)})
    return careers


def player_ids():
    with closing(research_connection()) as conn:
        return [row[0] for row in conn.execute(
            "SELECT DISTINCT player_id FROM player_seasons WHERE season BETWEEN ? AND ? ORDER BY player_id",
            (FIRST, CURRENT))]


def save_json(output, name, value):
    (output / (name + ".json")).write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf8")


def unpack(envelope):
    return json.loads(gzip.decompress(base64.b64decode(envelope["gzip"])))


def export_catalog(output):
    output.mkdir(parents=True, exist_ok=True)
    (output.parent / "favicon.svg").write_bytes((ROOT / "frontend/public/favicon.svg").read_bytes())
    (output.parent / ".nojekyll").touch()

    comp_ids = set(SCENARIOS["players"])

    def save(name, value):
        save_json(output, name, value)
        if name.startswith("prospects-"):
            for prospect in value:
                comp_ids.update(comp["player_id"] for comp in prospect["projection"]["comps"])
        elif isinstance(value, dict) and "projection" in value and "comps" in value:
            comp_ids.update(comp["player_id"] for comp in value["comps"])

    save("questions", main.load_questions())
    save("starters", {"pool": starter_pool(), "labels": main.DIM_LABELS})
    save("research", main.research_report())
    save("catalog", main.replay_catalog())
    report = main._replay_report()
    for year, cohort in report["origins"].items():
        cases = {case["player_id"]: case for case in report["cases"] if str(case["origin"]) == year}
        save(f"replay-{year}", {"cases": cases, "horizons": cohort["horizons"], "sample": cohort["sample"]})

    for model in SCENARIOS["models"]:
        save(f"prospects-{model}", [
            main.evaluate_prospect(CustomProspectRequest(**preset["data"]), model)
            for preset in SCENARIOS["prospects"]
        ])
    comp_ids.update(export_prospect_web(output))

    rows = []
    ids = player_ids()
    for player_id in ids:
        player, seasons, dna = main._fetch_player_and_seasons(player_id)
        player.pop("birth_month", None)
        player.pop("enriched", None)
        for flag in ("is_stable_starter", "is_active_starter"):
            player[flag] = bool(player[flag])
        save(player_id, {"player": player, "seasons": seasons, "dna": main._format_dna(dna)})
        for index, season in enumerate(seasons):
            tier = career_tier(seasons[:index + 1], player)
            row = {key: player[key] for key in (
                "player_id", "full_name", "position", "pos_group", "headshot_url", "draft_info",
                "draft_pick", "height_in", "weight_lbs", "starter_seasons_hist", "is_stable_starter",
                "is_active_starter", "latest_season")}
            row.update({key: season[key] for key in (
                "season", "season_label", "team", "age", "experience", "gp", "mpg", "ppg", "rpg",
                "apg", "spg", "bpg", "tov", "fg_pct", "fg3_pct", "ft_pct", "ts_pct", "rts_pct", "impact_score")})
            if dna:
                row.update({key: dna[key] for key in ("archetype_en", "archetype_zh")})
            rows.append({**row, "nba_tier": tier})
    save("players", rows)
    save("players-latest", [row for row in rows if row["season"] == row["latest_season"]])
    for year in range(FIRST, CURRENT + 1):
        save(f"players-{year}", [row for row in rows if row["season"] == year])
    save("careers", career_histories(set(ids) | comp_ids))
    summary = main.stats_summary(Response())
    summary.update(total_player_seasons=len(rows), total_players=len(ids),
                   seasons_min=min(row["season"] for row in rows))
    summary["season_range"] = " to ".join(
        f"{year - 1}-{str(year)[-2:]}" for year in (summary["seasons_min"], summary["seasons_max"]))
    save("summary", summary)


def export_forecasts(output, previous=None, shard=0, shards=1):
    output.mkdir(parents=True, exist_ok=True)
    fingerprint = hashlib.sha256()
    for path in (BUNDLE_PATH, ARTIFACT, RESEARCH):
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                fingerprint.update(block)
    fingerprint.update(os.environ.get("HOOPATLAS_SOURCE_REVISION", "local").encode())
    model_key = fingerprint.hexdigest()
    for index, pid in enumerate(player_ids()[shard::shards], 1):
        player, seasons, _ = main._fetch_player_and_seasons(pid)
        name = f"forecast-{pid}"
        rookie = any(career_tier(seasons[:i + 1], player)["rookie"] for i in range(len(seasons)))
        latest_rookie = len(seasons) == 1 and bool(career_tier(seasons, player)["rookie"])
        first_played = next((season for season in seasons if season["gp"] > 0), seasons[0])
        with closing(research_connection()) as conn:
            baselines = [dict(row) for row in conn.execute(
                "SELECT * FROM season_baselines WHERE season IN (?, ?) ORDER BY season",
                (first_played["season"], seasons[-1]["season"]))]
        key = hashlib.sha256(json.dumps([model_key, SCENARIOS["adjustments"], player, seasons, baselines],
                                       sort_keys=True, allow_nan=False).encode()).hexdigest()
        old = previous / (name + ".json") if previous else None
        if old and old.is_file() and (envelope := json.loads(old.read_text(encoding="utf8"))).get("key") == key:
            save_json(output, name, envelope)
            variants = unpack(envelope) if pid in SCENARIOS["players"] else None
        else:
            variants = {}
            for model in SCENARIOS["models"]:
                for first in ([False, True] if rookie and not latest_rookie else [False]):
                    variant = model + ("-rookie" if first else "")
                    variants[variant] = main.get_player_projection(pid, model, first)
                    for preset, adjustments in enumerate(SCENARIOS["adjustments"]):
                        variants[f"{variant}-{preset}"] = main.player_what_if(pid, WhatIfRequest(**adjustments), model, first)
                if latest_rookie:
                    for suffix in ["", *[f"-{i}" for i in range(len(SCENARIOS["adjustments"]))]]:
                        variants[f"{model}-rookie{suffix}"] = variants[f"{model}{suffix}"]
            # Store losslessly; only a single player's forecasts are decoded in the browser.
            raw = json.dumps(variants, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
            save_json(output, name, {"key": key, "gzip": base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode("ascii")})
        if pid in SCENARIOS["players"]:
            for variant, forecast in variants.items():
                save_json(output, f"{pid}-{variant}", forecast)
        if index % 25 == 0:
            print(f"Shard {shard}: {index} players", flush=True)


def export(output, previous=None):
    export_catalog(output)
    export_forecasts(output, previous)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2] == "catalog":
        export_catalog(output)
    elif len(sys.argv) > 2 and sys.argv[2] == "forecasts":
        export_forecasts(output, None, int(sys.argv[3]), int(sys.argv[4]))
    else:
        export(output)
