"""Comprehensive v2 verification tests for HoopAtlas."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.main import app
from data.db import get_connection
from ml.playstyle import DNA_DIMS, evaluate_playstyle_quiz, load_questions
from ml.translator import evaluate_custom_prospect

client = TestClient(app)


def test_explorer_pools_and_prime_previews():
    def players(pool, **filters):
        response = client.get("/api/players", params={"pool": pool, "prime": True, **filters})
        assert response.status_code == 200
        return response.json()

    current = players("current")
    historical = players("historical")
    assert current["total"] + historical["total"] == players("mixed")["total"]
    assert all(row["season"] == 2027 for row in current["items"])
    assert all(row["season"] < 2027 for row in historical["items"])
    assert not players("current", search="Kobe Bryant")["items"]
    peak = players("historical", search="Kobe Bryant")["items"][0]
    assert peak == players("mixed", search="Kobe Bryant")["items"][0]
    assert peak == players("prime", search="Kobe Bryant")["items"][0]
    assert players("prime")["total"] == current["total"] + historical["total"]
    latest = players("mixed", search="LeBron James")["items"][0]
    best = players("prime", search="LeBron James", prime=False)["items"][0]
    assert best["season"] < latest["season"] == 2027
    assert best["impact_score"] > latest["impact_score"]
    assert players("prime", search="LeBron James", season=2027)["items"] == [latest]
    final = players("historical", search="Kobe Bryant", season=2016)["items"][0]
    assert final["season"] == 2016 and peak["impact_score"] > final["impact_score"]
    rookie = players("historical", search="Kobe Bryant", rookies_only=True)["items"][0]
    assert rookie["season"] == 1997


def test_db_completeness_and_draft_backfill():
    conn = get_connection()
    try:
        seasons = [r[0] for r in conn.execute("SELECT DISTINCT season FROM player_seasons ORDER BY season").fetchall()]
        assert min(seasons) <= 2001 and max(seasons) >= 2027 and len(seasons) >= 27

        total_rows = conn.execute("SELECT COUNT(*) FROM player_seasons").fetchone()[0]
        assert total_rows >= 13000

        # Verify isqualified=false fixed 2011-12 and 2026-27 gaps
        c2012 = conn.execute("SELECT COUNT(*) FROM player_seasons WHERE season = 2012").fetchone()[0]
        c2027 = conn.execute("SELECT COUNT(*) FROM player_seasons WHERE season = 2027").fetchone()[0]
        assert c2012 >= 470, f"Expected >=470 players in 2011-12, got {c2012}"
        assert c2027 >= 490, f"Expected >=490 players in 2026-27, got {c2027}"

        # Verify async draft pick & height backfill
        has_draft = conn.execute("SELECT COUNT(*) FROM players WHERE draft_pick IS NOT NULL").fetchone()[0]
        has_ht = conn.execute("SELECT COUNT(*) FROM players WHERE height_in IS NOT NULL").fetchone()[0]
        assert has_draft >= 1200, f"Expected >=1200 drafted players, got {has_draft}"
        assert has_ht >= 1800, f"Expected >=1800 players with height, got {has_ht}"

        aj = conn.execute("SELECT * FROM players WHERE player_id = '5142718'").fetchone()
        assert aj is not None and "Dybantsa" in aj["full_name"]
        assert aj["draft_pick"] == 1

        # Zero NaN/Inf on derived metrics
        for row in conn.execute("SELECT ts_pct, impact_score, pts36, reb36, ast36 FROM player_seasons LIMIT 500").fetchall():
            for v in row:
                assert math.isfinite(float(v))
    finally:
        conn.close()


def test_aj_dybantsa_projection_drivers_and_what_if():
    r = client.get("/api/players/5142718/projection")
    assert r.status_code == 200
    data = r.json()
    assert len(data["projection"]) == 10
    assert len(data["comps"]) >= 5
    assert len(data["projection_drivers"]) == 6

    prob_sum = sum(t["probability"] for t in data["tier_probabilities"])
    assert abs(prob_sum - 100.0) <= 0.5

    for yr in data["projection"]:
        for metric, band in yr["metrics"].items():
            assert band["floor"] <= band["median"] <= band["ceiling"], f"Invalid fan band for {metric}"

    # What-If monotonicity: boosting TS% & APG must lift projected peak impact
    rw = client.post(
        "/api/players/5142718/what-if",
        json={"delta_fg3_pct": 8.0, "delta_ts_pct": 6.0, "delta_apg": 2.5, "delta_tov": -0.5, "delta_stocks": 0.6, "delta_mpg": 0.0},
    )
    assert rw.status_code == 200
    wdata = rw.json()
    assert wdata["peak_impact_projected"] > data["peak_impact_projected"]


def test_compare_endpoint():
    r = client.post("/api/compare", json={"player_ids": ["5142718", "5104157", "4594268"]})
    assert r.status_code == 200
    body = r.json()
    assert len(body["players"]) == 3
    for entry in body["players"]:
        assert len(entry["projection"]["projection"]) == 10
        assert entry["career"][-1]["season"] == entry["projection"]["current_season"]


def test_rookie_comparison_includes_observed_career():
    response = client.post("/api/compare?rookie=true", json={"player_ids": ["3202"]})
    assert response.status_code == 200
    entry = response.json()["players"][0]
    assert entry["career"][0]["season"] == entry["projection"]["current_season"]
    assert entry["career"][-1]["season"] > entry["projection"]["current_season"]


def test_custom_prospect_translation_monotonicity():
    base = {
        "name": "Test Wing",
        "competition_level": "hs_elite",
        "age": 18,
        "pos_group": "W",
        "height_in": 79,
        "wingspan_in": 83,
        "ppg": 18.0,
        "rpg": 6.0,
        "apg": 3.0,
        "spg": 1.2,
        "bpg": 0.7,
        "tov": 2.5,
        "fg_pct": 44.0,
        "fg3_pct": 33.0,
        "ft_pct": 72.0,
    }
    stronger = {
        **base,
        "competition_level": "ncaa_high",
        "ppg": 23.0,
        "fg_pct": 52.0,
        "fg3_pct": 40.0,
        "ft_pct": 85.0,
    }
    r_base = evaluate_custom_prospect(base)
    r_strong = evaluate_custom_prospect(stronger)

    assert r_strong["translated_rookie_stats"]["ppg"] > r_base["translated_rookie_stats"]["ppg"]
    assert r_strong["translated_rookie_stats"]["impact_score"] > r_base["translated_rookie_stats"]["impact_score"]
    assert r_strong["projection"]["peak_impact_projected"] > r_base["projection"]["peak_impact_projected"]


def test_prospect_zero_stats_are_not_replaced_with_defaults():
    result = evaluate_custom_prospect({"ppg": 0, "rpg": 0, "apg": 0, "spg": 0,
                                       "bpg": 0, "tov": 0, "fg3_pct": 0}, include_drivers=False)
    assert all(result["input_summary"][key] == 0
               for key in ("ppg", "rpg", "apg", "spg", "bpg", "tov", "fg3_pct"))


def test_questions_100_schema_and_branching_playbooks():
    data = load_questions()
    qs = data["questions"]
    assert len(qs) == 100
    assert len(data.get("express_ids", [])) == 30
    playbooks = [q for q in qs if q["type"].startswith("playbook_")]
    assert len(playbooks) == 24
    for pq in playbooks:
        pb = pq["playbook"]
        assert len(pb["players"]) == 10
        assert pb["court"] in ("half", "full")
        assert sum(1 for p in pb["players"] if p.get("isUser")) == 1
        assert set(pb.get("optionBranches", {}).keys()) == {"A", "B", "C", "D"}
    for q in qs:
        assert q.get("prompt_en") and q.get("prompt_zh")
    blob = json.dumps(qs, ensure_ascii=False).lower()
    for banned in ["lebron", "curry", "kobe", "jokic", "nba"]:
        assert banned not in blob


def test_playstyle_dna_calibration_and_stable_starter_pool():
    # 1. Verify iconic archetypes are accurately separated in starter-calibrated DNA
    conn = get_connection()
    try:
        klay = conn.execute(
            "SELECT d.* FROM player_dna d JOIN players p ON p.player_id=d.player_id WHERE p.full_name='Klay Thompson'"
        ).fetchone()
        gobert = conn.execute(
            "SELECT d.* FROM player_dna d JOIN players p ON p.player_id=d.player_id WHERE p.full_name='Rudy Gobert'"
        ).fetchone()
        assert klay is not None and klay["three_pt_spacing"] > 82 and klay["on_ball_creation"] < 55
        assert gobert is not None and gobert["rim_protection"] > 88 and gobert["pace_versatility"] < 65
    finally:
        conn.close()

    # 2. Verify order sensitivity + stable starter enforcement
    data = load_questions()
    qs = data["questions"]
    ans_forward, ans_reverse = {}, {}
    for q in qs:
        qid = str(q["id"])
        if q["type"] in ("playbook_order", "order"):
            keys = [o["key"] for o in q["options"]]
            ans_forward[qid] = keys
            ans_reverse[qid] = list(reversed(keys))
        elif q["type"] in ("playbook_choice", "choice"):
            ans_forward[qid] = "A"
            ans_reverse[qid] = "D"
        else:
            ans_forward[qid] = 5
            ans_reverse[qid] = 1

    res_f = evaluate_playstyle_quiz(ans_forward, era_filter="all")
    res_r = evaluate_playstyle_quiz(ans_reverse, era_filter="all")
    assert len(res_f["top_matches"]) == 3 and len(res_r["top_matches"]) == 3

    for m in res_f["top_matches"] + res_r["top_matches"]:
        assert m["is_stable_starter"] is True and m["starter_seasons_hist"] >= 2

    total_delta = sum(abs(res_f["user_dna"][d] - res_r["user_dna"][d]) for d in DNA_DIMS)
    assert total_delta > 120.0

    r_api = client.post("/api/quiz/evaluate", json={"answers": ans_forward, "era_filter": "active"})
    assert r_api.status_code == 200
    for m in r_api.json()["top_matches"]:
        assert m["is_active_starter"] is True
