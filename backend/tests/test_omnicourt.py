import json
import sys
from contextlib import closing
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import app
from data.research import COMPLETE, CURRENT, FIRST, ZONES, research_connection, valid_snapshot
from ml.omni_features import COMPONENTS, OUTCOMES, outcomes
from ml.nba_tiers import adjust_rim_protection, career_tier, development_weight, forecast_horizons, nba_tier
from ml.replay_omni import ELIGIBLE_ORIGINS, REPLAY_PATH, calibration_origins
from ml.train_omni import REPORT, combine

client = TestClient(app)


def test_forecast_age_cap_across_models_and_scenarios():
    assert list(forecast_horizons(35)) == list(range(1, 11))
    assert list(forecast_horizons(44)) == [1]
    assert not list(forecast_horizons(45))
    for model in ("legacy", "omnicourt", "adaptive", "boosting", "ridge", "comps", "aging"):
        path = f"/api/players/1966/projection?model={model}"
        response = client.get(path)
        assert response.status_code == 200
        result = response.json()
        assert 35 < result["current_age"] < 45
        assert result["projection"][-1]["age"] == 45
        assert len(result["projection"]) == 45 - result["current_age"]
        assert result["peak_impact_projected"] == max(point["metrics"]["impact_score"]["median"]
                                                      for point in result["projection"])
        if "contributions" in result:
            assert len(result["contributions"]) == len(result["projection"])
    scenario = client.post("/api/players/1966/what-if?model=adaptive", json={"delta_bpg": 1}).json()
    assert scenario["projection"][-1]["age"] == 45
    compared = client.post("/api/compare?model=adaptive", json={"player_ids": ["1966"]}).json()
    assert compared["players"][0]["projection"]["projection"][-1]["age"] == 45


def test_season_roles_rookie_grades_and_sample_guards():
    base = dict(age=22, minutes=1200, mpg=26, ppg=10, impact_score=0, gp=46, season=2025)
    rows = [dict(base, mpg=15, impact_score=-2)] + [
        dict(base, impact_score=impact) for impact in (0, 4.2, 5.2, 6.5)]
    roles = [nba_tier(row) for row in rows]
    assert [role["level"] for role in roles] == ["bench", "starter", "all_star", "star", "superstar"]
    shares = [development_weight(role, row) for role, row in zip(roles, rows)]
    assert shares == sorted(set(shares)) and shares[-1] < 1
    veteran = dict(rows[-1], age=33)
    assert not nba_tier(veteran)["high_upside"]
    assert 0 < development_weight(nba_tier(veteran), veteran) < shares[-1]
    tiny = dict(rows[-1], minutes=120, ppg=35)
    provisional = nba_tier(tiny, True)
    assert provisional["limited"] and not provisional["high_upside"]
    assert development_weight(provisional, tiny) == 0
    rookies = [dict(base, impact_score=-2, mpg=minutes, ppg=points)
               for minutes, points in [(10, 4), (15, 7), (24, 10), (30, 16), (30, 20)]]
    grades = [career_tier([row], {}) for row in rookies]
    assert [grade["rookie"] for grade in grades] == ["developing", "rotation", "starter", "standout", "elite"]
    shares = [development_weight(grade, row) for grade, row in zip(grades, rookies)]
    assert shares == sorted(set(shares))
    assert career_tier([base, dict(base, season=2026, experience=1)], {})["rookie"] is None
    assert career_tier([dict(base, season=FIRST)], {})["rookie"] is None


def test_rookie_ladder_is_season_local_and_sorted_before_paging():
    path = "/api/players?rookies_only=true&sort_by=rookie_tier"
    ladder = client.get(path + "&season=2008&limit=100").json()
    assert all(row["nba_tier"]["rookie"] for row in ladder["items"])
    assert client.get(path + "&season=2008&limit=3&page=2").json()["items"] == ladder["items"][3:6]
    durant = next(row for row in ladder["items"] if row["full_name"] == "Kevin Durant")
    assert durant["nba_tier"]["rookie"] == "elite" and durant["nba_tier"]["high_upside"]
    assert client.get(path + "&season=2009&search=Kevin%20Durant").json()["total"] == 0
    assert client.get(path + "&season=1991&search=Michael%20Jordan").json()["total"] == 0
    assert client.get(path + "&season=2024&search=Wembanyama").json()["items"][0]["nba_tier"]["rookie"] == "elite"
    assert client.get(path + "&search=Wembanyama").json()["total"] == 0


def test_rookie_comparison_uses_debut_inputs_and_separate_cache():
    path = "/api/players/3202"
    latest = client.get(path + "/projection").json()
    rookie = client.get(path + "/projection?rookie=true").json()
    assert latest["current_season"] > 2008 and latest["nba_tier"]["rookie"] is None
    assert rookie["current_season"] == 2008 and rookie["current_age"] == 19
    assert rookie["nba_tier"]["rookie"] == "elite" and len(rookie["history"]) == 1
    assert all(row["season"] == 2008 for row in rookie["profiles"])
    assert client.post(path + "/what-if?rookie=true", json={}).json() == rookie
    comparison = client.post("/api/compare?rookie=true", json={"player_ids": ["5142718", "3202", "4594268"]}).json()
    assert comparison["players"][1]["projection"] == rookie
    assert all(entry["projection"]["nba_tier"]["rookie"] for entry in comparison["players"])
    assert comparison["players"][1]["latest_season"]["ppg"] == 20.3
    assert client.get(path + "/projection").json() == latest
    jordan = client.get("/api/players?season=1991&search=Michael%20Jordan").json()["items"][0]
    assert client.get(f"/api/players/{jordan['player_id']}/projection?rookie=true").status_code == 422


def test_nba_weights_apply_to_blends_not_component_models_or_custom():
    path = "/api/players/5104157"
    for mode in ("legacy", "adaptive", "ridge"):
        result = client.get(f"{path}/projection?model={mode}").json()
        tier, mix = result["nba_tier"], result["model_blend"]
        assert tier["level"] == "superstar" and tier["rookie"] is None and tier["high_upside"]
        assert np.isclose(mix["ml_weight"] + mix["comp_weight"] + mix["aging_weight"], 1)
        assert result["peak_impact_projected"] == max(point["metrics"]["impact_score"]["median"]
                                                      for point in result["projection"])
        if mode == "ridge":
            assert tier["development_weight"] == 0
            assert all(item["weights"]["ridge"] == 1 for item in result["contributions"][0].values())
        else:
            assert mix["aging_weight"] >= tier["development_weight"] > 0
            assert client.post(f"{path}/what-if?model={mode}", json={}).json() == result
            scenario = client.post(f"{path}/what-if?model={mode}", json={"delta_mpg": -8}).json()
            assert scenario["nba_tier"]["development_weight"] == tier["development_weight"]
            custom = client.post(f"/api/prospect/evaluate?model={mode}", json={}).json()["projection"]
            assert "nba_tier" not in custom and "aging_weight" not in custom["model_blend"]


def test_elite_rim_protection_uses_observed_rates_not_identity():
    history = [dict(age=age, minutes=2000, mpg=30, bpg=3, blk36=3.6) for age in range(20, 23)]
    point = {"age": 24, "metrics": {"mpg": {"median": 35}, "bpg": {"floor": 1, "median": 2, "ceiling": 3}}}
    result = {"nba_tier": {"level": "starter"}, "forecast_model": "legacy", "projection": [point]}
    assert "rim_protection" not in adjust_rim_protection(result, history[:2])
    assert "rim_protection" not in adjust_rim_protection(result, [*history[:2], dict(history[-1], minutes=499)])
    assert "rim_protection" not in adjust_rim_protection(dict(result, forecast_model="ridge"), history)
    assert "rim_protection" not in adjust_rim_protection(dict(result, nba_tier=None), history)
    adjusted = adjust_rim_protection(result, history)
    assert adjusted["rim_protection"]["blocks_per_36"] == 3.6
    assert abs(point["metrics"]["bpg"]["median"] - (2 * 0.05 + 3.5 * 0.95)) < 0.01


def test_blocks_scenario_and_compare_use_same_forecast():
    path = "/api/players/5104157"
    for mode in ("legacy", "adaptive"):
        result = client.get(f"{path}/projection?model={mode}").json()
        comparison = client.post(f"/api/compare?model={mode}", json={"player_ids": ["5104157"]}).json()
        assert comparison["players"][0]["projection"] == result
        assert result["rim_protection"]["shares"][0] > result["rim_protection"]["shares"][-1]
        scenario = client.post(f"{path}/what-if?model={mode}", json={"delta_bpg": 1}).json()
        assert scenario["history"][-1]["metrics"]["spg"] == result["history"][-1]["metrics"]["spg"]
        assert scenario["projection"][0]["metrics"]["bpg"]["median"] > result["projection"][0]["metrics"]["bpg"]["median"]
        for forecast in (result, scenario):
            for point in forecast["projection"]:
                band = point["metrics"]["bpg"]
                assert 0 <= band["floor"] <= band["median"] <= band["ceiling"]
        assert "rim_protection" not in client.get(f"{path}/projection?model={mode}&rookie=true").json()
    assert client.post(f"{path}/what-if", json={"delta_bpg": 3}).status_code == 422


def test_history_union_and_zone_reconciliation():
    with closing(research_connection()) as conn:
        years = {row[0] for row in conn.execute("SELECT DISTINCT season FROM player_seasons")}
        assert years == set(range(FIRST, CURRENT + 1))
        assert not conn.execute("SELECT 1 FROM player_seasons GROUP BY player_id,season HAVING count(*)>1").fetchone()
        assert not conn.execute("SELECT 1 FROM players GROUP BY player_id HAVING count(*)>1").fetchone()
        assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
        assert conn.execute("SELECT min(season) FROM main.player_seasons").fetchone()[0] == 2001
        for year, raw in conn.execute("SELECT season,stats FROM research.snapshots"):
            assert FIRST <= year <= CURRENT
            stats = json.loads(raw)
            if "attempts" in stats:
                assert sum(stats[zone + "_att"] for zone in ZONES) == stats["attempts"]
                assert all(0 <= stats[zone + "_made"] <= stats[zone + "_att"] for zone in ZONES)
    assert valid_snapshot({"season": 2024, "gp": 50, "fga": 10}, {"attempts": 40}) == {}
    assert client.get("/api/players?season=1990").json()["total"] == 0


def test_censoring_and_missing_component_redistribution():
    pool = {"pid": np.array(["active", "gone", "partial"]), "year": np.array([2025, 2025, 2026]),
            "labels": {("active", 2026): [1] * 8, ("partial", 2027): [3] * 8}}
    target = outcomes(pool, 1, COMPLETE)
    assert target[0, -1] == 1 and target[1, -1] == 0 and np.isnan(target[1, :-1]).all()
    assert np.isnan(target[2]).all()
    values, weights = combine(np.array([[2, 4, np.nan], [5, 6, 7]]), [0.25, 0.25, 0.5])
    assert values[0] == 3 and weights[0, -1] == 0
    assert np.allclose(weights.sum(axis=1), 1)


def test_calibration_precedes_holdout_for_every_target():
    report = json.loads(REPORT.read_text(encoding="utf8"))
    assert len(report["horizons"]) == 10
    for horizon, row in report["horizons"].items():
        assert max(row["folds"]) + int(horizon) <= row["origin"]
        assert row["origin"] + int(horizon) == COMPLETE
        for metric in OUTCOMES:
            for calibration in row["calibration"][metric]:
                assert len(calibration["weights"]) == len(COMPONENTS)
                assert min(calibration["weights"]) >= 0
                assert np.isclose(sum(calibration["weights"]), 1)
            assert row["scores"]["adaptive"][metric]["n"] > 0
        assert 0 <= row["scores"]["adaptive"]["survival"]["brier"] <= 1


def test_career_replay_cutoffs_and_durant():
    report = json.loads(REPLAY_PATH.read_text(encoding="utf8"))
    assert report["targets"] == OUTCOMES
    assert set(map(int, report["origins"])) == set(ELIGIBLE_ORIGINS)
    for origin, cohort in report["origins"].items():
        for horizon, evaluation in cohort["horizons"].items():
            calibrated = evaluation["calibration_horizon"]
            assert calibrated <= int(horizon)
            assert evaluation["calibration_origins"] == calibration_origins(int(origin), calibrated)
            assert max(evaluation["calibration_origins"]) + calibrated <= int(origin)
            assert int(origin) + int(horizon) <= COMPLETE
            assert evaluation["scores"]["adaptive"]["survival"]["n"] == cohort["sample"]
            assert evaluation["scores"]["adaptive"]["ppg"]["n"] > 0
    response = client.get("/api/models/replays")
    assert response.status_code == 200
    catalog = response.json()
    assert len(catalog["cases"]) == sum(catalog["origins"].values())
    assert all("future" not in row for row in catalog["cases"])
    durant = [row for row in catalog["cases"] if row["name"] == "Kevin Durant"]
    assert {(row["origin"], row["season_number"]) for row in durant} == {(2008, 1), (2009, 2)}
    with closing(research_connection()) as conn:
        for entry in durant:
            origin, pid = entry["origin"], entry["player_id"]
            replay = client.get(f"/api/models/replays/{origin}/{pid}").json()
            assert len(replay["future"]) == 10
            tier = replay["nba_tier"]
            assert tier["rookie"] == ("elite" if origin == 2008 else None)
            assert tier["high_upside"]
            weight = tier["development_weight"]
            assert 0 < weight < 1
            history = {row["season"]: row for row in conn.execute(
                "SELECT * FROM player_seasons WHERE player_id=?", (pid,))}
            assert np.isclose(replay["baseline"][1], history[origin]["ppg"])
            for point in replay["future"]:
                season = point["season"]
                played = season in history and history[season]["gp"] >= 10
                assert point["actual"][-1] == int(played)
                if played:
                    assert np.isclose(point["actual"][1], history[season]["ppg"])
                else:
                    assert point["actual"][:-1] == [None] * (len(OUTCOMES) - 1)
                assert set(point["forecasts"]) == {*COMPONENTS, "adaptive"}
                base = np.array(point["forecasts"]["adaptive"])
                aging = np.array(point["forecasts"]["aging"])
                assert np.allclose(point["tiered"][:2], base[:2] * (1 - weight) + aging[:2] * weight, atol=0.000051)
                assert np.array_equal(point["tiered"][2:], base[2:])
                assert replay["horizons"][str(season - origin)]["scores"]["tiered"]["survival"]["n"] == replay["sample"]
                for bands in point["forecasts"].values():
                    assert np.isfinite(bands).all()
                    assert all(floor <= center <= ceiling for floor, center, ceiling in bands[:-1])
                    assert 0 <= bands[-1][1] <= 1
    assert client.get("/api/models/replays/2008/not-a-player").status_code == 404


def test_mode_isolation_and_player_profile():
    path = "/api/players/5142718/projection"
    assert client.get(path + "?model=unknown").status_code == 422
    forecast = client.get(path + "?model=adaptive").json()
    assert forecast["forecast_model"] == "adaptive"
    assert forecast["depth"] == "tracking" and forecast["profiles"][-1]["attempts"] > 0
    assert all(peer["player_id"] != "5142718" and peer["overlap"] > 0 for peer in forecast["comps"])
    assert len(forecast["projection"]) == 10
    for point, mix in zip(forecast["projection"], forecast["contributions"]):
        assert 0 <= point["survival_rate"] <= 100
        for band in point["metrics"].values():
            assert band["floor"] <= band["median"] <= band["ceiling"]
        for record in mix.values():
            assert min(record["weights"].values()) >= 0
            assert np.isclose(sum(record["weights"].values()), 1)
            assert set(record["weights"]) == set(COMPONENTS)
    assert any(sum(weight > 1e-6 for weight in record["weights"].values()) > 1
               for year in forecast["contributions"] for record in year.values())
    assert client.get(path).json()["forecast_model"] == "legacy"
    assert client.get(path + "?model=omnicourt").json()["forecast_model"] == "omnicourt"
    comparison = client.post("/api/compare?model=adaptive", json={"player_ids": ["5142718", "1035"]}).json()
    assert comparison["players"][0]["projection"] == forecast
    assert comparison["players"][1]["projection"]["depth"] == "shots"
    adjusted = client.post("/api/players/5142718/what-if?model=adaptive", json={"delta_apg": 2}).json()
    assert adjusted["forecast_model"] == "adaptive" and adjusted["projection"] != forecast["projection"]


def test_early_career_and_hypothetical_have_no_fake_tracking():
    profile = client.get("/api/players/dbb-abdelal01/projection?model=omnicourt").json()
    assert profile["left_censored"] and profile["depth"] == "base"
    assert "attempts" not in profile["profiles"][0] and "speed_def" not in profile["profiles"][0]
    assert all(peer["comp_season"] < profile["current_season"] for peer in profile["comps"])
    response = client.post("/api/prospect/evaluate?model=adaptive", json={
        "name": "Test Wing", "competition_level": "hs_elite", "age": 18, "pos_group": "W",
        "height_in": 79, "wingspan_in": 83, "ppg": 18, "rpg": 6, "apg": 3, "spg": 1.2,
        "bpg": 0.7, "tov": 2.5, "fg_pct": 44, "fg3_pct": 33, "ft_pct": 72})
    assert response.status_code == 200
    custom = response.json()["projection"]
    assert custom["forecast_model"] == "adaptive" and custom["depth"] == "base"
    assert "speed_off" not in custom["profiles"][0] and custom["profiles"][0]["ftr"] is None
