"""Historical career replay: train at each completed-season cutoff, then reveal actuals."""
import json
from contextlib import closing

import numpy as np
from threadpoolctl import threadpool_limits

from data.research import COMPLETE, FIRST, research_connection
from ml.features import TARGETS
from ml.nba_tiers import blend_development, development_weight, nba_tier
from ml.omni_features import OUTCOMES, VERSION, prepare, outcomes
from ml.train_omni import MODES, DIRECTORY, calibrate, evaluate, forecast, score

REPLAY_PATH = DIRECTORY / "omnicourt-replay.json"
ORIGINS = (2008, 2009, 2015, 2016)
ELIGIBLE_ORIGINS = tuple(origin for origin in ORIGINS if origin + 10 <= COMPLETE)


def calibration_origins(origin, horizon):
    return list(range(max(FIRST + horizon + 2, origin - horizon - 2), origin - horizon + 1))


def add_tier_replays(report):
    for case in report["cases"]:
        row = dict(zip(TARGETS, case["baseline"]), age=case["age"], minutes=case["minutes"])
        tier = nba_tier(row, case["season_number"] == 1)
        weight = development_weight(tier, row)
        case["nba_tier"] = {**tier, "development_weight": weight}
        for point in case["future"]:
            bands = np.array(point["forecasts"]["adaptive"])
            blend_development(bands, np.asarray(point["forecasts"]["aging"]), weight)
            point["tiered"] = bands.round(4).tolist()
    for year, cohort in report["origins"].items():
        cases = [case for case in report["cases"] if case["origin"] == int(year)]
        for offset, horizon in cohort["horizons"].items():
            points = [case["future"][int(offset) - 1] for case in cases]
            actual = np.array([point["actual"] for point in points], dtype=float)
            horizon["scores"]["tiered"] = score(actual, np.array([point["tiered"] for point in points]))


def replay_cases():
    matrix, pool = prepare(replay=True)
    with closing(research_connection()) as conn:
        names = dict(conn.execute("SELECT player_id, full_name FROM players"))
    report = {"version": VERSION, "targets": OUTCOMES, "origins": {}, "cases": [],
              "min_games": 15, "min_minutes": 250}
    for origin in ELIGIBLE_ORIGINS:
        indices = np.flatnonzero((pool["year"] == origin) & (pool["entry_year"] >= origin - 1))
        record = {"sample": len(indices), "horizons": {}}
        report["origins"][origin] = record
        cases = {index: {"player_id": str(pool["pid"][index]), "name": names[pool["pid"][index]],
                         "origin": origin, "season_number": int(origin - pool["entry_year"][index] + 1),
                         "age": int(pool["age"][index]), "minutes": float(pool["minutes"][index]),
                         "baseline": pool["stats"][index].tolist(), "future": []} for index in indices}
        report["cases"].extend(cases.values())
        last_calibration, last_horizon, last_origins = None, None, None
        for horizon in range(1, 11):
            origins = calibration_origins(origin, horizon)
            if origins:
                assert max(origins) + horizon <= origin
                folds = [evaluate(matrix, pool, horizon, known_origin) for known_origin in origins]
                last_calibration = calibrate(*(np.concatenate(values) for values in list(zip(*folds))[:3]))
                last_horizon, last_origins = horizon, origins
            if last_calibration is None:
                raise ValueError("No earlier calibration")
            predictions, _, levels, sample_indices = evaluate(matrix, pool, horizon, origin)
            selected = np.isin(sample_indices, indices)
            predictions, levels = predictions[selected], levels[selected]
            selected_indices = sample_indices[selected]
            assert np.array_equal(selected_indices, indices)
            truth = outcomes(pool, horizon, origin + horizon)[indices]
            forecasts, scores = {}, {}
            calibration = last_calibration
            for mode in MODES:
                bands, _ = forecast(predictions, calibration, levels, mode)
                if last_horizon < horizon:
                    ratio = np.sqrt(horizon / last_horizon)
                    from ml.train_omni import BOUNDS
                    center = bands[:, :-1, 1:2]
                    bands[:, :-1] = np.clip(center + (bands[:, :-1] - center) * ratio,
                                            BOUNDS[:-1, 0, None], BOUNDS[:-1, 1, None])
                forecasts[mode] = bands
                scores[mode] = score(truth, bands)
            persistence = np.column_stack([pool["stats"][indices], np.ones(len(indices))])
            scores["persistence"] = score(truth, np.repeat(persistence[:, :, None], 3, axis=2))
            record["horizons"][horizon] = {"scores": scores, "calibration_horizon": last_horizon,
                                          "calibration_origins": last_origins}
            for position, index in enumerate(indices):
                actual = [round(float(value), 4) if np.isfinite(value) else None for value in truth[position]]
                cases[index]["future"].append({"season": origin + horizon, "actual": actual,
                    "forecasts": {mode: np.round(bands[position], 4).tolist() for mode, bands in forecasts.items()}})
            print(origin, horizon, "rookies/sophomores:", len(indices), "calibration:", last_horizon,
                  "Impact MAE:", scores["adaptive"]["impact_score"]["mae"], flush=True)
    temp = REPLAY_PATH.with_suffix(".json.tmp")
    try:
        temp.write_text(json.dumps(report, ensure_ascii=True, allow_nan=False, separators=(",", ":")), encoding="utf8")
        temp.replace(REPLAY_PATH)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        replay_cases()
