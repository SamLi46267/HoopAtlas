"""Run from backend with python -m ml.train_omni. Never updates the legacy bundle."""
import json
from pathlib import Path

import joblib
import numpy as np
from scipy.optimize import minimize
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from data.research import COMPLETE, FIRST
from ml.features import TARGETS, impact_to_tier
from ml.omni_features import (
    BASE, COLUMNS, COMPONENTS, GROUPS, OUTCOMES, VERSION, neighbors, outcomes, peer_forecast, prepare,
)

DIRECTORY = Path(__file__).resolve().parents[1] / "data/models"
ARTIFACT = DIRECTORY / (VERSION + ".joblib")
REPORT = DIRECTORY / (VERSION + ".json")
PARAMS = dict(max_iter=48, max_leaf_nodes=12, learning_rate=0.09, max_bins=64,
              l2_regularization=6, early_stopping=False, random_state=42)
BOUNDS = np.array([[-6.5, 11.5], [0, 50], [0, 30], [0, 25], [0, 7], [0, 9], [0, 1], [0, 48], [0, 1]])
MODES = [*COMPONENTS, "adaptive"]
DEPTHS = ["base", "shots", "tracking"]


def depth(matrix):
    shots = np.isfinite(matrix[:, COLUMNS.index("rim_share")])
    tracked = np.isfinite(matrix[:, COLUMNS.index("speed_def")])
    return np.where(tracked, 2, shots.astype(int))


def fit_models(matrix, target, current):
    known = np.isfinite(target[:, -1])
    observed = target[:, -1] == 1
    fitted = {"ridge": [], "boosting": [], "omnicourt": [], "aging": {}}
    for selected, columns in ((observed, slice(None, -1)), (known, -1)):
        ridge = make_pipeline(SimpleImputer(add_indicator=True, keep_empty_features=True), StandardScaler(), Ridge(alpha=100))
        fitted["ridge"].append(ridge.fit(matrix[selected, :BASE], target[selected, columns]))
    for index in range(len(OUTCOMES)):
        selected = known if index == len(TARGETS) else observed
        for key, width in (("boosting", BASE), ("omnicourt", len(COLUMNS))):
            fitted[key].append(HistGradientBoostingRegressor(**PARAMS).fit(
                matrix[selected, :width], target[selected, index]))
    delta = target.copy()
    delta[:, :-1] -= current
    for age in range(19, 41):
        group = known & (np.abs(matrix[:, 0] - age) <= 2)
        average = np.nansum(delta[group], axis=0) / np.isfinite(delta[group]).sum(axis=0).clip(1)
        for pos in range(3):
            sample = delta[group & (matrix[:, 2] == pos)]
            fitted["aging"][age, pos] = (np.nansum(sample, axis=0) + 30 * average) / (
                np.isfinite(sample).sum(axis=0) + 30)
    return fitted


def components(models, matrix, current, peers):
    ridge = np.column_stack([model.predict(matrix[:, :BASE]) for model in models["ridge"]])
    boosted = np.column_stack([model.predict(matrix[:, :BASE]) for model in models["boosting"]])
    omni = np.column_stack([model.predict(matrix) for model in models["omnicourt"]])
    aging = np.stack([models["aging"][int(np.clip(row[0], 19, 40)), int(row[2])] for row in matrix])
    aging[:, :-1] += current
    result = np.stack([omni, boosted, ridge, peers, aging], axis=2)
    return np.clip(result, BOUNDS[:, 0, None], BOUNDS[:, 1, None])


def learn_weights(inputs, truth, prior):
    complete = np.isfinite(inputs).all(axis=1)
    if complete.sum() < 40:
        return prior.copy()
    design = inputs[complete]
    actual = truth[complete]
    residual = (design - actual[:, None]) / max(actual.std(), 0.01)
    gram = residual.T @ residual
    penalty = 4 if len(actual) >= 500 else 12
    solution = minimize(lambda weights: weights @ gram @ weights + penalty * np.sum((weights - prior) ** 2),
                        prior, method="SLSQP", bounds=[(0, 1)] * len(prior),
                        constraints={"type": "eq", "fun": lambda weights: weights.sum() - 1})
    weights = np.maximum(solution.x, 0) if solution.success else prior
    return weights / weights.sum()


def combine(inputs, weights):
    eligible = np.isfinite(inputs)
    active = eligible * weights
    empty = active.sum(axis=-1) < 1e-8
    active[empty, 0] = 1
    active /= active.sum(axis=-1, keepdims=True)
    return np.nansum(inputs * active, axis=-1), active


def calibrate(predictions, truth, levels):
    calibration = {}
    for index, metric in enumerate(OUTCOMES):
        mask = np.isfinite(truth[:, index])
        actual, inputs = truth[mask, index], predictions[mask, index]
        prior = np.full(len(COMPONENTS), 1 / len(COMPONENTS))
        pooled = learn_weights(inputs, actual, prior)
        results = []
        for level in range(len(DEPTHS)):
            subset = levels[mask] == level
            count = int(subset.sum())
            credit = count / (count + 260) if count >= 80 else 0
            weights = credit * learn_weights(inputs[subset], actual[subset], pooled) + (1 - credit) * pooled
            results.append({"n": count, "pool_n": len(actual), "weights": weights.tolist(), "bands": {}})
            for mode_index, mode in enumerate(MODES):
                center, _ = combine(inputs, weights if mode == "adaptive" else np.eye(len(COMPONENTS))[mode_index])
                residual = actual - center
                if metric == "survival":
                    offsets = np.array([0, residual.mean(), 0])
                else:
                    offsets = np.quantile(residual, [0.1, 0.5, 0.9])
                    if credit:
                        offsets = credit * np.quantile(residual[subset], [0.1, 0.5, 0.9]) + (1 - credit) * offsets
                results[-1]["bands"][mode] = offsets.tolist()
        calibration[metric] = results
    return calibration


def forecast(predictions, calibration, levels, mode):
    result = np.empty((*predictions.shape[:2], 3))
    contributions = np.empty_like(predictions)
    for index, metric in enumerate(OUTCOMES):
        for depth_index in np.unique(levels):
            record = calibration[metric][depth_index]
            weights = record["weights"] if mode == "adaptive" else np.eye(len(COMPONENTS))[COMPONENTS.index(mode)]
            rows = levels == depth_index
            center, contributions[rows, index] = combine(predictions[rows, index], weights)
            bands = center[:, None] + record["bands"][mode]
            result[rows, index] = np.clip(bands, *BOUNDS[index])
    return result, contributions


def score(truth, forecasts):
    results = {}
    for index, metric in enumerate(OUTCOMES):
        known = np.isfinite(truth[:, index])
        actual = truth[known, index]
        lower, center, upper = forecasts[known, index].T
        errors = actual - center
        if metric == "survival":
            results[metric] = {"n": len(actual), "brier": round(float(np.mean(errors ** 2)), 5),
                               "observed": round(float(actual.mean()), 4), "predicted": round(float(center.mean()), 4)}
        else:
            results[metric] = {"n": len(actual), "mae": round(float(np.abs(errors).mean()), 5),
                               "rmse": round(float(np.sqrt(np.mean(errors ** 2))), 5),
                               "coverage": round(float(np.mean((actual >= lower) & (actual <= upper))), 4)}
    return results


def evaluate(matrix, pool, horizon, origin):
    indices = np.flatnonzero(pool["year"] == origin)
    target = outcomes(pool, horizon, origin)
    models = fit_models(matrix, target, pool["stats"])
    peers = np.stack([peer_forecast(matches, target) for matches in neighbors(pool, indices, origin, horizon)])
    predicted = components(models, matrix[indices], pool["stats"][indices], peers)
    actual = outcomes(pool, horizon, origin + horizon)[indices]
    return predicted, actual, depth(matrix[indices]), indices


def benchmark(matrix, pool, horizon):
    test_origin = COMPLETE - horizon
    origins = list(range(test_origin - horizon - 2, test_origin - horizon + 1))
    assert min(origins) - horizon >= FIRST and max(origins) + horizon <= test_origin
    folds = [evaluate(matrix, pool, horizon, origin) for origin in origins]
    calibration = calibrate(*(np.concatenate(values) for values in list(zip(*folds))[:3]))
    predictions, actual, levels, indices = evaluate(matrix, pool, horizon, test_origin)
    reference = np.column_stack([pool["stats"][indices], np.ones(len(indices))])
    scores = {"persistence": score(actual, np.repeat(reference[:, :, None], 3, axis=2))}
    subgroups, ablations = {}, {}
    for mode in MODES:
        bands, _ = forecast(predictions, calibration, levels, mode)
        scores[mode] = score(actual, bands)
        subgroups[mode] = {}
        for key, mask in {"young": pool["age"][indices] <= 23, "veteran": pool["age"][indices] >= 30,
                          "limited": pool["minutes"][indices] < 1100, "guard": pool["pos"][indices] == 0,
                          "wing": pool["pos"][indices] == 1, "big": pool["pos"][indices] == 2}.items():
            if (actual[mask, -1] == 1).sum() >= 10:
                result = score(actual[mask], bands[mask])
                subgroups[mode][key] = {name: result[name] for name in ("impact_score", "survival")}
    target = outcomes(pool, horizon, test_origin)
    if horizon in (1, 3, 5):
        train = target[:, -1] == 1
        valid = actual[:, -1] == 1
        for key, columns in {"full": [], **GROUPS}.items():
            keep = [index for index, name in enumerate(COLUMNS) if name not in columns]
            reduced = matrix[:, keep]
            estimator = HistGradientBoostingRegressor(**PARAMS).fit(reduced[train], target[train, 0])
            estimate = estimator.predict(reduced[indices[valid]])
            ablations[key] = round(float(np.mean(np.abs(estimate - actual[valid, 0]))), 5)
    summary = {"origin": test_origin, "folds": origins, "scores": scores, "subgroups": subgroups,
               "ablation_mae": ablations, "calibration": calibration}
    return summary, fit_models(matrix, outcomes(pool, horizon, COMPLETE), pool["stats"])


def train():
    matrix, pool = prepare()
    print("Eligible snapshots:", len(matrix), "Coverage:", pool["coverage"], flush=True)
    report = {"version": VERSION, "training_end": COMPLETE, "coverage": pool["coverage"], "horizons": {}}
    bundle = {"version": VERSION, "pool": pool, "models": {}, "calibration": {}}
    for horizon in range(1, 11):
        result, models = benchmark(matrix, pool, horizon)
        report["horizons"][horizon] = result
        bundle["models"][horizon] = models
        bundle["calibration"][horizon] = result["calibration"]
        print(horizon, {key: value["impact_score"]["mae"] for key, value in result["scores"].items()}, flush=True)
    eligible = pool["year"] + 5 <= COMPLETE
    futures = np.column_stack([outcomes(pool, horizon, COMPLETE)[eligible, 0] for horizon in range(1, 6)])
    peak = np.nan_to_num(futures, nan=-6.5).max(axis=1)
    bundle["tiers"] = HistGradientBoostingClassifier(**PARAMS).fit(matrix[eligible], [impact_to_tier(value) for value in peak])
    bundle["baseline"] = np.nanmedian(matrix[pool["year"] < COMPLETE], axis=0)
    DIRECTORY.mkdir(exist_ok=True)
    for path in (ARTIFACT, REPORT):
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            if path == ARTIFACT:
                joblib.dump(bundle, temporary, compress=3)
            else:
                temporary.write_text(json.dumps(report, allow_nan=False, separators=(",", ":")), encoding="utf8")
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        train()
