"""Train the draft-aware hybrid multi-horizon NBA development projection ensemble.

Strict time-ordered validation:
    Train transitions ending <= 2021
    Validate transitions ending 2022..2026

Saves:
    backend/data/models/projection_bundle.joblib
    backend/data/models/model_metrics.json (includes val_scatter + feature_importances)
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.db import get_connection
from ml.features import (
    FEATURE_LABELS,
    MODEL_FEATURES,
    TARGETS,
    TIER_LABELS,
    build_feature_row,
    feat_to_model_vec,
    feat_to_sim_vec,
    impact_to_tier,
)

MODELS_DIR = ROOT / "data" / "models"
BUNDLE_PATH = MODELS_DIR / "projection_bundle.joblib"
METRICS_PATH = MODELS_DIR / "model_metrics.json"

VAL_CUTOFF = 2021
HORIZONS = [1, 2, 3, 4, 5]


def load_player_histories(conn):
    players_meta = {}
    for r in conn.execute(
        """
        SELECT player_id, full_name, position, pos_group, headshot_url,
               draft_info, draft_year, draft_round, draft_pick,
               height_in, weight_lbs, is_stable_starter
        FROM players
        """
    ).fetchall():
        players_meta[r["player_id"]] = dict(r)

    histories: Dict[str, List[dict]] = defaultdict(list)
    for r in conn.execute(
        "SELECT * FROM player_seasons ORDER BY player_id, season ASC"
    ).fetchall():
        histories[r["player_id"]].append(dict(r))

    return players_meta, histories


def compute_aging_curves(histories: Dict[str, List[dict]], players_meta: dict) -> dict:
    buckets = {
        "G": defaultdict(lambda: defaultdict(list)),
        "W": defaultdict(lambda: defaultdict(list)),
        "B": defaultdict(lambda: defaultdict(list)),
        "ALL": defaultdict(lambda: defaultdict(list)),
    }

    for pid, seasons in histories.items():
        pg = players_meta.get(pid, {}).get("pos_group", "W")
        by_s = {int(s["season"]): s for s in seasons}
        for s in seasons:
            yr = int(s["season"])
            if yr >= 2027 or (yr + 1) not in by_s:
                continue
            nxt = by_s[yr + 1]
            if float(s["minutes"]) < 300 or float(nxt["minutes"]) < 300:
                continue
            age = int(s["age"])
            if age < 19 or age > 38:
                continue
            for col in TARGETS:
                d = float(nxt[col]) - float(s[col])
                buckets[pg][age][col].append(d)
                buckets["ALL"][age][col].append(d)

    curves: Dict[str, Dict[str, Dict[str, float]]] = {}
    for pg in ["G", "W", "B", "ALL"]:
        curves[pg] = {}
        for age in range(19, 39):
            curves[pg][str(age)] = {}
            for col in TARGETS:
                vals = buckets[pg][age][col]
                if len(vals) < 15:
                    vals = buckets["ALL"][age][col]
                raw = float(np.median(vals)) if vals else 0.0
                if col == "ts_pct":
                    raw = float(np.clip(raw, -0.025, 0.025))
                elif col == "mpg":
                    raw = float(np.clip(raw, -3.5, 3.0))
                elif col == "impact_score":
                    raw = float(np.clip(raw, -1.2, 1.1))
                elif col == "ppg":
                    raw = float(np.clip(raw, -2.5, 2.5))
                else:
                    raw = float(np.clip(raw, -1.2, 1.2))
                curves[pg][str(age)][col] = round(raw, 4)
    return curves


def build_sim_index(histories: Dict[str, List[dict]], players_meta: dict) -> dict:
    entries = []
    sim_vecs = []

    for pid, seasons in histories.items():
        meta = players_meta.get(pid)
        if not meta:
            continue
        by_s = {int(s["season"]): s for s in seasons}
        for idx, s in enumerate(seasons):
            yr = int(s["season"])
            if yr > 2025:
                continue
            if float(s["minutes"]) < 350 or int(s["gp"]) < 20:
                continue
            feat = build_feature_row(
                seasons[: idx + 1],
                pos_group=meta["pos_group"],
                apply_rookie_shrinkage=False,
                bio=meta,
            )
            vec = feat_to_sim_vec(feat)

            future = []
            for h in range(1, 11):
                fy = yr + h
                if fy > 2026:
                    future.append(None)
                elif fy in by_s and float(by_s[fy]["gp"]) >= 10:
                    fs = by_s[fy]
                    future.append(
                        {
                            "season": fy,
                            "age": int(fs["age"]),
                            "impact_score": round(float(fs["impact_score"]), 2),
                            "ppg": round(float(fs["ppg"]), 2),
                            "rpg": round(float(fs["rpg"]), 2),
                            "apg": round(float(fs["apg"]), 2),
                            "spg": round(float(fs["spg"]), 2),
                            "bpg": round(float(fs["bpg"]), 2),
                            "ts_pct": round(float(fs["ts_pct"]), 4),
                            "mpg": round(float(fs["mpg"]), 1),
                        }
                    )
                else:
                    future.append({"dropped": True, "season": fy, "age": int(s["age"]) + h})

            entries.append(
                {
                    "player_id": pid,
                    "full_name": meta["full_name"],
                    "pos_group": meta["pos_group"],
                    "headshot_url": meta["headshot_url"],
                    "draft_pick": meta.get("draft_pick"),
                    "season": yr,
                    "age": int(s["age"]),
                    "experience": int(s["experience"]),
                    "impact_score": round(float(s["impact_score"]), 2),
                    "ppg": round(float(s["ppg"]), 1),
                    "rpg": round(float(s["rpg"]), 1),
                    "apg": round(float(s["apg"]), 1),
                    "spg": round(float(s["spg"]), 1),
                    "bpg": round(float(s["bpg"]), 1),
                    "ts_pct": round(float(s["ts_pct"]), 4),
                    "mpg": round(float(s["mpg"]), 1),
                    "future": future,
                }
            )
            sim_vecs.append(vec)

    return {
        "entries": entries,
        "matrix": np.array(sim_vecs, dtype=float),
    }


def train_models() -> dict:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    try:
        players_meta, histories = load_player_histories(conn)
    finally:
        conn.close()

    print(f"[train] Loaded {len(histories)} players for draft-aware training...")

    regressors: Dict[int, Dict[str, dict]] = {}
    metrics_summary: Dict[str, object] = {
        "val_split": f"Train target <= {VAL_CUTOFF}, Holdout 2022–2026",
        "horizons": {},
        "tier_classifier": {},
        "feature_importances": [],
        "val_scatter": [],
        "total_players": len(histories),
        "total_pairs_h1": 0,
    }

    h1_val_meta: List[dict] = []
    h1_val_preds: Dict[str, np.ndarray] = {}
    h1_val_actuals: Dict[str, np.ndarray] = {}
    h1_X_va: np.ndarray | None = None

    for h in HORIZONS:
        X_train, X_val = [], []
        y_train = {t: [] for t in TARGETS}
        y_val = {t: [] for t in TARGETS}
        naive_val = {t: [] for t in TARGETS}

        for pid, seasons in histories.items():
            meta = players_meta.get(pid, {})
            pg = meta.get("pos_group", "W")
            by_s = {int(s["season"]): s for s in seasons}
            for idx, s in enumerate(seasons):
                yr = int(s["season"])
                target_yr = yr + h
                if target_yr > 2026 or target_yr not in by_s:
                    continue
                if float(s["minutes"]) < 250 or int(s["gp"]) < 15:
                    continue
                tgt = by_s[target_yr]
                if float(tgt["minutes"]) < 150 or int(tgt["gp"]) < 10:
                    continue

                feat = build_feature_row(
                    seasons[: idx + 1], pos_group=pg, apply_rookie_shrinkage=True, bio=meta
                )
                vec = feat_to_model_vec(feat)
                is_val = target_yr > VAL_CUTOFF
                if is_val:
                    X_val.append(vec)
                    if h == 1:
                        h1_val_meta.append(
                            {
                                "name": meta.get("full_name", pid),
                                "season": f"{target_yr - 1}-{str(target_yr)[-2:]}",
                                "age": int(tgt["age"]),
                            }
                        )
                    for t in TARGETS:
                        y_val[t].append(float(tgt[t]))
                        naive_val[t].append(float(s[t]))
                else:
                    X_train.append(vec)
                    for t in TARGETS:
                        y_train[t].append(float(tgt[t]))

        X_tr = np.array(X_train, dtype=float)
        X_va = np.array(X_val, dtype=float)
        if h == 1:
            metrics_summary["total_pairs_h1"] = int(len(X_tr) + len(X_va))
            h1_X_va = X_va

        regressors[h] = {}
        h_metrics = {"train_n": int(len(X_tr)), "val_n": int(len(X_va)), "targets": {}}

        for t in TARGETS:
            yt = np.array(y_train[t], dtype=float)
            yv = np.array(y_val[t], dtype=float)
            nv = np.array(naive_val[t], dtype=float)

            hgbr = HistGradientBoostingRegressor(
                max_depth=5,
                learning_rate=0.045,
                max_iter=200,
                min_samples_leaf=22,
                l2_regularization=2.5,
                random_state=42,
            )
            ridge = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("ridge", Ridge(alpha=30.0)),
                ]
            )
            hgbr.fit(X_tr, yt)
            ridge.fit(X_tr, yt)

            pred = 0.65 * hgbr.predict(X_va) + 0.35 * ridge.predict(X_va)
            if h == 1 and t in ("impact_score", "ppg"):
                h1_val_preds[t] = pred
                h1_val_actuals[t] = yv

            mae = float(mean_absolute_error(yv, pred))
            r2 = float(r2_score(yv, pred))
            naive_mae = float(mean_absolute_error(yv, nv))

            h_metrics["targets"][t] = {
                "mae": round(mae, 4),
                "r2": round(r2, 4),
                "naive_mae": round(naive_mae, 4),
                "improvement_pct": round((naive_mae - mae) / max(1e-6, naive_mae) * 100.0, 2),
            }
            regressors[h][t] = {"hgbr": hgbr, "ridge": ridge}

        metrics_summary["horizons"][f"y{h}"] = h_metrics
        imp_m = h_metrics["targets"]["impact_score"]
        ppg_m = h_metrics["targets"]["ppg"]
        print(
            f"[train] Horizon +{h} (train={len(X_tr)}, val={len(X_va)}): "
            f"Impact MAE={imp_m['mae']:.3f} vs naive {imp_m['naive_mae']:.3f} (R2={imp_m['r2']:.3f}) | "
            f"PPG MAE={ppg_m['mae']:.2f} vs naive {ppg_m['naive_mae']:.2f} (R2={ppg_m['r2']:.3f})"
        )

    # Save representative 240-point holdout scatter sample for Model Lab chart
    if h1_val_meta and "impact_score" in h1_val_preds and "ppg" in h1_val_preds:
        rng = np.random.default_rng(42)
        n_pts = min(240, len(h1_val_meta))
        idxs = rng.choice(len(h1_val_meta), size=n_pts, replace=False)
        scatter = []
        for i in idxs:
            m = h1_val_meta[int(i)]
            scatter.append(
                {
                    "name": m["name"],
                    "season": m["season"],
                    "actual_ppg": round(float(h1_val_actuals["ppg"][int(i)]), 1),
                    "pred_ppg": round(float(h1_val_preds["ppg"][int(i)]), 1),
                    "actual_impact": round(float(h1_val_actuals["impact_score"][int(i)]), 2),
                    "pred_impact": round(float(h1_val_preds["impact_score"][int(i)]), 2),
                }
            )
        metrics_summary["val_scatter"] = scatter

    # Permutation feature importance on +3 yr Impact Score (long-term development drivers!)
    if h1_X_va is not None and 3 in regressors:
        imp_model = regressors[1]["impact_score"]["hgbr"]
        perm = permutation_importance(
            imp_model, h1_X_va, h1_val_actuals["impact_score"], n_repeats=5, random_state=42
        )
        pairs = sorted(
            zip(MODEL_FEATURES, perm.importances_mean),
            key=lambda x: x[1],
            reverse=True,
        )[:10]
        total_imp = sum(max(0.0, float(v)) for _, v in pairs) or 1.0
        metrics_summary["feature_importances"] = [
            {
                "feature": f,
                "label_en": FEATURE_LABELS.get(f, {}).get("en", f),
                "label_zh": FEATURE_LABELS.get(f, {}).get("zh", f),
                "importance": round(max(0.0, float(v)) / total_imp * 100.0, 1),
            }
            for f, v in pairs
        ]

    # Train 5-year peak tier classifier (draft-aware)
    Xc_tr, yc_tr, Xc_va, yc_va = [], [], [], []
    tier_to_idx = {k: i for i, k in enumerate(TIER_LABELS)}

    for pid, seasons in histories.items():
        meta = players_meta.get(pid, {})
        pg = meta.get("pos_group", "W")
        by_s = {int(s["season"]): s for s in seasons}
        for idx, s in enumerate(seasons):
            yr = int(s["season"])
            if yr > 2022 or float(s["minutes"]) < 250 or int(s["gp"]) < 15:
                continue
            future_impacts = [
                float(by_s[yr + h]["impact_score"])
                for h in range(1, 6)
                if (yr + h) in by_s and float(by_s[yr + h]["gp"]) >= 15
            ]
            peak_imp = -1.5 if not future_impacts else max(future_impacts)
            label = tier_to_idx[impact_to_tier(peak_imp)]
            feat = build_feature_row(
                seasons[: idx + 1], pos_group=pg, apply_rookie_shrinkage=True, bio=meta
            )
            vec = feat_to_model_vec(feat)
            if yr + 4 > VAL_CUTOFF:
                Xc_va.append(vec)
                yc_va.append(label)
            else:
                Xc_tr.append(vec)
                yc_tr.append(label)

    clf = HistGradientBoostingClassifier(
        max_depth=5,
        learning_rate=0.045,
        max_iter=200,
        min_samples_leaf=20,
        l2_regularization=2.5,
        random_state=42,
    )
    clf.fit(np.array(Xc_tr), np.array(yc_tr))
    val_preds = clf.predict(np.array(Xc_va))
    acc = float(np.mean(val_preds == np.array(yc_va)))
    within1 = float(np.mean(np.abs(val_preds - np.array(yc_va)) <= 1))
    metrics_summary["tier_classifier"] = {
        "train_n": len(Xc_tr),
        "val_n": len(Xc_va),
        "exact_accuracy": round(acc, 4),
        "within_one_tier_accuracy": round(within1, 4),
    }
    print(f"[train] Tier Classifier: exact={acc:.3f}, within-1-tier={within1:.3f}")

    # Baseline neutral feature vector (league median starter) for counterfactual Projection Drivers
    baseline_feat = np.median(np.array(Xc_tr, dtype=float), axis=0)

    print("[train] Computing aging curves and draft-aware CARMELO similarity index...")
    aging_curves = compute_aging_curves(histories, players_meta)
    sim_index = build_sim_index(histories, players_meta)
    metrics_summary["sim_index_size"] = len(sim_index["entries"])

    bundle = {
        "features": MODEL_FEATURES,
        "targets": TARGETS,
        "tier_labels": TIER_LABELS,
        "regressors": regressors,
        "tier_classifier": clf,
        "aging_curves": aging_curves,
        "sim_index": sim_index,
        "baseline_feat": baseline_feat,
    }
    joblib.dump(bundle, BUNDLE_PATH, compress=3)
    METRICS_PATH.write_text(json.dumps(metrics_summary, indent=2), encoding="utf-8")
    print(f"[train] Saved bundle to {BUNDLE_PATH} ({BUNDLE_PATH.stat().st_size / 1e6:.2f} MB)")
    return metrics_summary


if __name__ == "__main__":
    train_models()
