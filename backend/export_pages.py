"""Export the read-only GitHub Pages edition from a prepared local installation."""
import json
import sys
from contextlib import closing
from pathlib import Path

from fastapi import Response

from api import main
from api.schemas import CustomProspectRequest, WhatIfRequest
from ml.nba_tiers import career_tier
from ml.playstyle import starter_pool
from export_prospect_web import export_prospect_web
from data.research import research_connection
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


def export(output):
    output.mkdir(parents=True, exist_ok=True)
    (output.parent / "favicon.svg").write_bytes((ROOT / "frontend/public/favicon.svg").read_bytes())
    (output.parent / ".nojekyll").touch()

    comp_ids = set(SCENARIOS["players"])

    def save(name, value):
        target = output / (name + ".json")
        target.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf8")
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
    for player_id in SCENARIOS["players"]:
        player, seasons, dna = main._fetch_player_and_seasons(player_id)
        print(player["full_name"], flush=True)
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
            if not tier["rookie"] and index != len(seasons) - 1:
                continue
            rookie = bool(tier["rookie"])
            for model in SCENARIOS["models"]:
                name = f"{player_id}-{model}" + ("-rookie" if rookie else "")
                if (output / (name + ".json")).exists():
                    raise FileExistsError("Use a clean output directory")
                forecast = main.get_player_projection(player_id, model, rookie)
                save(name, forecast)
                if rookie and index == len(seasons) - 1:
                    save(f"{player_id}-{model}", forecast)
                for preset, adjustments in enumerate(SCENARIOS["adjustments"]):
                    what_if = main.player_what_if(player_id, WhatIfRequest(**adjustments), model, rookie)
                    save(f"{name}-{preset}", what_if)
    save("players", rows)
    save("careers", career_histories(comp_ids))
    summary = main.stats_summary(Response())
    summary.update(total_player_seasons=len(rows), total_players=len(SCENARIOS["players"]),
                   seasons_min=min(row["season"] for row in rows))
    summary["season_range"] = " to ".join(
        f"{year - 1}-{str(year)[-2:]}" for year in (summary["seasons_min"], summary["seasons_max"]))
    save("summary", summary)


if __name__ == "__main__":
    export(Path(sys.argv[1]))
