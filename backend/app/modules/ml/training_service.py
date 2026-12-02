"""Reproducible ML Training, Chronological Validation & Baseline Evaluation Pipeline."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import uuid
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    IsolationForest,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    recall_score,
    r2_score,
    roc_auc_score,
    root_mean_squared_error,
    confusion_matrix,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from backend.app.models.ml_model import MLModel
from backend.app.services.auth_service import record_audit_log
from backend.app.modules.ml.artifact_security import save_secure_artifact
from backend.app.modules.ml.feature_engineering import (
    add_cyclical_time_features,
    chronological_train_val_test_split,
    verify_no_temporal_leakage,
)
from backend.app.modules.ml.synthetic_data_service import (
    SYNTHETIC_DATA_PROVENANCE,
    generate_maintenance_impact_dataset,
    generate_traffic_density_series,
    generate_train_movement_dataset,
)

SUPPORTED_TASKS = [
    "TRAIN_DELAY",
    "TRAFFIC_DENSITY",
    "MAINTENANCE_IMPACT",
    "DISRUPTION_RISK",
    "ANOMALY_DETECTION",
]

RISK_LABELS = ["LOW", "MEDIUM", "HIGH"]


def _build_preprocessor(cat_cols: List[str], num_cols: List[str]) -> ColumnTransformer:
    transformers = []
    if cat_cols:
        transformers.append(
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                cat_cols,
            )
        )
    if num_cols:
        transformers.append(("num", StandardScaler(), num_cols))
    return ColumnTransformer(transformers=transformers, remainder="drop")


def _compute_training_stats(
    train_df: pd.DataFrame,
    cat_cols: List[str],
    num_cols: List[str],
    target_series: Optional[pd.Series] = None,
) -> Dict[str, Any]:
    """Captures baseline feature distributions & quantiles strictly from train_df for drift monitoring."""
    numeric_stats: Dict[str, Any] = {}
    for col in num_cols:
        vals = train_df[col].astype(float).to_numpy()
        std_val = float(np.std(vals))
        q10, q25, q50, q75, q90 = [float(x) for x in np.quantile(vals, [0.10, 0.25, 0.50, 0.75, 0.90])]
        # Build 5-bin histogram on training values for PSI calculation
        edges = np.quantile(vals, [0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        edges = np.unique(edges)
        if len(edges) >= 3:
            counts, bin_edges = np.histogram(vals, bins=edges)
            probs = ((counts + 0.5) / (counts.sum() + 0.5 * len(counts))).tolist()
            edge_list = [round(float(e), 4) for e in bin_edges]
        else:
            probs = [1.0]
            edge_list = [round(float(np.min(vals)), 4), round(float(np.max(vals)) + 1.0, 4)]

        numeric_stats[col] = {
            "mean": round(float(np.mean(vals)), 4),
            "std": round(std_val if std_val > 1e-6 else 1.0, 4),
            "min": round(float(np.min(vals)), 4),
            "max": round(float(np.max(vals)), 4),
            "q10": round(q10, 4),
            "q25": round(q25, 4),
            "q50": round(q50, 4),
            "q75": round(q75, 4),
            "q90": round(q90, 4),
            "hist_edges": edge_list,
            "hist_probs": [round(float(p), 5) for p in probs],
        }

    categorical_stats: Dict[str, Any] = {}
    for col in cat_cols:
        vc = train_df[col].astype(str).value_counts(normalize=True)
        categorical_stats[col] = {k: round(float(v), 4) for k, v in vc.items()}

    target_summary: Dict[str, Any] = {}
    if target_series is not None:
        if pd.api.types.is_numeric_dtype(target_series):
            tvals = target_series.astype(float).to_numpy()
            target_summary = {
                "mean": round(float(np.mean(tvals)), 4),
                "std": round(float(np.std(tvals)), 4),
                "q50": round(float(np.median(tvals)), 4),
                "q90": round(float(np.quantile(tvals, 0.90)), 4),
            }
        else:
            vc = target_series.astype(str).value_counts(normalize=True)
            target_summary = {k: round(float(v), 4) for k, v in vc.items()}

    return {
        "numeric": numeric_stats,
        "categorical": categorical_stats,
        "target_summary": target_summary,
        "train_row_count": len(train_df),
    }


def _extract_feature_importances(
    pipeline: Pipeline,
    val_X: pd.DataFrame,
    val_y: Any,
    feature_cols: List[str],
    scoring: Optional[str],
    seed: int,
) -> List[Dict[str, Any]]:
    """Computes model-backed global permutation feature importance on the validation split."""
    try:
        perm = permutation_importance(
            pipeline,
            val_X,
            val_y,
            n_repeats=5,
            random_state=seed,
            scoring=scoring,
        )
        raw = [
            {
                "feature": col,
                "importance": round(float(max(0.0, perm.importances_mean[i])), 5),
                "std": round(float(perm.importances_std[i]), 5),
            }
            for i, col in enumerate(feature_cols)
        ]
        total = sum(item["importance"] for item in raw)
        for item in raw:
            item["normalized_share"] = round(item["importance"] / total, 4) if total > 0 else round(1.0 / max(1, len(raw)), 4)
        raw.sort(key=lambda x: x["importance"], reverse=True)
        return raw
    except Exception:
        return [{"feature": col, "importance": 0.0, "std": 0.0, "normalized_share": 0.0} for col in feature_cols]


def _regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    abs_err = np.abs(y_true - y_pred)
    p90_err = float(np.quantile(abs_err, 0.90))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(abs_err) / denom * 100.0) if denom > 1e-6 else 0.0
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "p90_abs_error": round(p90_err, 4),
        "wape_pct": round(wape, 2),
    }


def _train_regression_task(
    task_type: str,
    df: pd.DataFrame,
    time_col: str,
    target_col: str,
    cat_cols: List[str],
    num_cols: List[str],
    entity_key_cols: Optional[List[str]],
    baseline_type: str,
    seed: int,
    min_clip: float,
) -> Dict[str, Any]:
    feature_cols = cat_cols + num_cols
    train_df, val_df, test_df = chronological_train_val_test_split(df, time_col)
    leakage_report = verify_no_temporal_leakage(
        train_df, val_df, test_df, time_col, target_col, feature_cols, entity_key_cols=entity_key_cols
    )

    X_train, y_train = train_df[feature_cols], train_df[target_col].astype(float).to_numpy()
    X_val, y_val = val_df[feature_cols], val_df[target_col].astype(float).to_numpy()
    X_test, y_test = test_df[feature_cols], test_df[target_col].astype(float).to_numpy()

    # Baseline predictions on test
    if baseline_type == "seasonal_naive" and "lag_prev_day" in test_df.columns:
        base_test_pred = test_df["lag_prev_day"].astype(float).to_numpy()
        baseline_name = "SeasonalNaiveBaseline(lag_prev_day)"
        naive_mae = float(mean_absolute_error(y_train, train_df["lag_prev_day"].astype(float).to_numpy()))
    elif baseline_type == "phase3_heuristic" and "scheduled_trains_in_window" in test_df.columns:
        hp = test_df["high_priority_trains_in_window"].astype(float).to_numpy()
        tot = test_df["scheduled_trains_in_window"].astype(float).to_numpy()
        base_test_pred = hp * 45.0 + np.maximum(0.0, tot - hp) * 22.5
        baseline_name = "Phase3DeterministicHeuristic"
        naive_mae = float(mean_absolute_error(y_train, np.full_like(y_train, float(np.mean(y_train)))))
    else:
        dummy = DummyRegressor(strategy="mean").fit(X_train, y_train)
        base_test_pred = dummy.predict(X_test)
        baseline_name = "MeanBaseline(DummyRegressor)"
        naive_mae = float(mean_absolute_error(y_train, np.full_like(y_train, float(np.mean(y_train)))))

    baseline_metrics = _regression_metrics(y_test, base_test_pred)
    baseline_metrics["baseline_name"] = baseline_name

    # Candidate pipelines (preprocessor strictly fitted on train inside Pipeline)
    candidates = [
        ("RidgeRegression", Ridge(alpha=1.0), {"alpha": 1.0}),
        (
            "RandomForestRegressor",
            RandomForestRegressor(n_estimators=120, max_depth=10, min_samples_leaf=3, random_state=seed),
            {"n_estimators": 120, "max_depth": 10, "min_samples_leaf": 3},
        ),
        (
            "HistGradientBoostingRegressor",
            HistGradientBoostingRegressor(max_iter=150, max_depth=6, learning_rate=0.07, random_state=seed),
            {"max_iter": 150, "max_depth": 6, "learning_rate": 0.07},
        ),
    ]

    candidate_results: List[Dict[str, Any]] = []
    best_entry: Optional[Dict[str, Any]] = None

    for algo_name, est, params in candidates:
        pipe = Pipeline([("prep", _build_preprocessor(cat_cols, num_cols)), ("model", est)])
        pipe.fit(X_train, y_train)
        val_pred = np.clip(pipe.predict(X_val), min_clip, None)
        val_metrics = _regression_metrics(y_val, val_pred)
        entry = {
            "algorithm_name": algo_name,
            "pipeline": pipe,
            "hyperparameters": params,
            "val_metrics": val_metrics,
        }
        candidate_results.append({"algorithm_name": algo_name, **val_metrics})
        if best_entry is None or val_metrics["mae"] < best_entry["val_metrics"]["mae"]:
            best_entry = entry

    assert best_entry is not None
    winner_pipe: Pipeline = best_entry["pipeline"]
    val_preds = np.clip(winner_pipe.predict(X_val), min_clip, None)
    residuals = y_val - val_preds
    q10 = float(np.quantile(residuals, 0.10))
    q90 = float(np.quantile(residuals, 0.90))

    test_pred = np.clip(winner_pipe.predict(X_test), min_clip, None)
    test_metrics = _regression_metrics(y_test, test_pred)
    mase = round(test_metrics["mae"] / max(1e-6, naive_mae), 4)
    test_metrics["mase"] = mase

    mae_improvement_pct = (
        round((baseline_metrics["mae"] - test_metrics["mae"]) / max(1e-6, baseline_metrics["mae"]) * 100.0, 2)
    )
    beats_baseline = test_metrics["mae"] < baseline_metrics["mae"]

    feat_imp = _extract_feature_importances(
        winner_pipe, X_val, y_val, feature_cols, "neg_mean_absolute_error", seed
    )
    training_stats = _compute_training_stats(train_df, cat_cols, num_cols, train_df[target_col])

    bundle = {
        "task_type": task_type,
        "model_kind": "regression",
        "algorithm_name": best_entry["algorithm_name"],
        "pipeline": winner_pipe,
        "feature_cols": feature_cols,
        "cat_cols": cat_cols,
        "num_cols": num_cols,
        "target_col": target_col,
        "min_clip": min_clip,
        "residual_quantiles": {"q10": round(q10, 4), "q90": round(q90, 4), "coverage": 0.80},
        "training_stats": training_stats,
        "feature_importance": feat_imp,
    }

    return {
        "algorithm_name": best_entry["algorithm_name"],
        "hyperparameters": {**best_entry["hyperparameters"], "random_seed": seed},
        "feature_cols": feature_cols,
        "metrics": test_metrics,
        "baseline_metrics": baseline_metrics,
        "comparison_summary": {
            "winner_selected_on": "validation_mae",
            "beats_baseline": beats_baseline,
            "mae_improvement_pct": mae_improvement_pct,
            "candidates_evaluated_on_val": candidate_results,
            "leakage_report": leakage_report,
        },
        "feature_importance": feat_imp,
        "training_stats": training_stats,
        "training_metadata": {
            "total_rows": len(df),
            "train_rows": len(train_df),
            "val_rows": len(val_df),
            "test_rows": len(test_df),
            "target_col": target_col,
            "provenance": SYNTHETIC_DATA_PROVENANCE,
            "residual_quantiles": {"q10": round(q10, 4), "q90": round(q90, 4)},
        },
        "bundle": bundle,
    }


def _train_disruption_risk(seed: int) -> Dict[str, Any]:
    raw = generate_train_movement_dataset(days=60, seed=seed)
    df = add_cyclical_time_features(raw)
    cat_cols = ["category", "priority", "track_section"]
    num_cols = [
        "hour",
        "day_of_week",
        "is_weekend",
        "is_peak_hour",
        "is_nocturnal",
        "scheduled_duration_min",
        "prior_hour_density",
        "active_maintenance_overlap",
        "sin_hour",
        "cos_hour",
    ]
    feature_cols = cat_cols + num_cols
    target_col = "disruption_risk"

    train_df, val_df, test_df = chronological_train_val_test_split(df, "event_timestamp")
    leakage_report = verify_no_temporal_leakage(
        train_df, val_df, test_df, "event_timestamp", target_col, feature_cols, entity_key_cols=["train_number"]
    )

    X_train, y_train = train_df[feature_cols], train_df[target_col].to_numpy()
    X_val, y_val = val_df[feature_cols], val_df[target_col].to_numpy()
    X_test, y_test = test_df[feature_cols], test_df[target_col].to_numpy()

    dummy = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
    base_pred = dummy.predict(X_test)
    baseline_metrics = {
        "baseline_name": "MajorityClassBaseline(DummyClassifier)",
        "accuracy": round(float(accuracy_score(y_test, base_pred)), 4),
        "f1_weighted": round(float(f1_score(y_test, base_pred, average="weighted", zero_division=0)), 4),
        "precision_weighted": round(float(precision_score(y_test, base_pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_test, base_pred, average="weighted", zero_division=0)), 4),
    }

    candidates = [
        (
            "LogisticRegression(balanced)",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed),
            {"max_iter": 1000, "class_weight": "balanced"},
        ),
        (
            "RandomForestClassifier(balanced)",
            RandomForestClassifier(n_estimators=140, max_depth=10, class_weight="balanced", random_state=seed),
            {"n_estimators": 140, "max_depth": 10, "class_weight": "balanced"},
        ),
        (
            "HistGradientBoostingClassifier",
            HistGradientBoostingClassifier(max_iter=140, max_depth=6, class_weight="balanced", random_state=seed),
            {"max_iter": 140, "max_depth": 6, "class_weight": "balanced"},
        ),
    ]

    candidate_results = []
    best_entry: Optional[Dict[str, Any]] = None
    for algo_name, est, params in candidates:
        pipe = Pipeline([("prep", _build_preprocessor(cat_cols, num_cols)), ("model", est)])
        pipe.fit(X_train, y_train)
        vpred = pipe.predict(X_val)
        vf1 = float(f1_score(y_val, vpred, average="weighted", zero_division=0))
        vacc = float(accuracy_score(y_val, vpred))
        entry = {
            "algorithm_name": algo_name,
            "pipeline": pipe,
            "hyperparameters": params,
            "val_f1_weighted": round(vf1, 4),
            "val_accuracy": round(vacc, 4),
        }
        candidate_results.append({"algorithm_name": algo_name, "f1_weighted": round(vf1, 4), "accuracy": round(vacc, 4)})
        if best_entry is None or vf1 > best_entry["val_f1_weighted"]:
            best_entry = entry

    assert best_entry is not None
    winner_pipe: Pipeline = best_entry["pipeline"]
    tpred = winner_pipe.predict(X_test)
    tproba = winner_pipe.predict_proba(X_test)
    classes = list(winner_pipe.named_steps["model"].classes_)

    # ROC AUC multiclass ovr
    try:
        roc_auc = round(float(roc_auc_score(y_test, tproba, multi_class="ovr", average="weighted", labels=classes)), 4)
    except Exception:
        roc_auc = None

    # Multiclass Brier score
    y_test_onehot = np.zeros_like(tproba)
    for i, label in enumerate(y_test):
        if label in classes:
            y_test_onehot[i, classes.index(label)] = 1.0
    brier_multi = round(float(np.mean(np.sum((tproba - y_test_onehot) ** 2, axis=1))), 4)

    cm = confusion_matrix(y_test, tpred, labels=RISK_LABELS).tolist()
    test_metrics = {
        "accuracy": round(float(accuracy_score(y_test, tpred)), 4),
        "precision_weighted": round(float(precision_score(y_test, tpred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_test, tpred, average="weighted", zero_division=0)), 4),
        "f1_weighted": round(float(f1_score(y_test, tpred, average="weighted", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_test, tpred, average="macro", zero_division=0)), 4),
        "roc_auc_ovr_weighted": roc_auc,
        "brier_score_multiclass": brier_multi,
        "confusion_matrix_labels": RISK_LABELS,
        "confusion_matrix": cm,
    }

    feat_imp = _extract_feature_importances(winner_pipe, X_val, y_val, feature_cols, "f1_weighted", seed)
    training_stats = _compute_training_stats(train_df, cat_cols, num_cols, train_df[target_col])

    return {
        "algorithm_name": best_entry["algorithm_name"],
        "hyperparameters": {**best_entry["hyperparameters"], "random_seed": seed},
        "feature_cols": feature_cols,
        "metrics": test_metrics,
        "baseline_metrics": baseline_metrics,
        "comparison_summary": {
            "winner_selected_on": "validation_f1_weighted",
            "beats_baseline": test_metrics["f1_weighted"] > baseline_metrics["f1_weighted"],
            "f1_gain": round(test_metrics["f1_weighted"] - baseline_metrics["f1_weighted"], 4),
            "candidates_evaluated_on_val": candidate_results,
            "leakage_report": leakage_report,
        },
        "feature_importance": feat_imp,
        "training_stats": training_stats,
        "training_metadata": {
            "total_rows": len(df),
            "train_rows": len(train_df),
            "val_rows": len(val_df),
            "test_rows": len(test_df),
            "target_col": target_col,
            "classes": classes,
            "provenance": SYNTHETIC_DATA_PROVENANCE,
        },
        "bundle": {
            "task_type": "DISRUPTION_RISK",
            "model_kind": "classification",
            "algorithm_name": best_entry["algorithm_name"],
            "pipeline": winner_pipe,
            "classes": classes,
            "feature_cols": feature_cols,
            "cat_cols": cat_cols,
            "num_cols": num_cols,
            "target_col": target_col,
            "training_stats": training_stats,
            "feature_importance": feat_imp,
        },
    }


def _train_anomaly_detection(seed: int) -> Dict[str, Any]:
    raw = generate_train_movement_dataset(days=60, seed=seed)
    num_cols = ["delay_minutes", "prior_hour_density", "scheduled_duration_min", "active_maintenance_overlap"]
    train_df, val_df, test_df = chronological_train_val_test_split(raw, "event_timestamp")
    leakage_report = verify_no_temporal_leakage(
        train_df, val_df, test_df, "event_timestamp", "is_injected_anomaly", num_cols
    )

    X_train = train_df[num_cols]
    X_test = test_df[num_cols]
    y_test = test_df["is_injected_anomaly"].astype(int).to_numpy()

    # Baseline: Z-score on delay_minutes fitted strictly on train_df
    delay_mean = float(train_df["delay_minutes"].mean())
    delay_std = max(1e-6, float(train_df["delay_minutes"].std()))
    z_scores = np.abs(test_df["delay_minutes"].to_numpy() - delay_mean) / delay_std
    z_pred = (z_scores > 2.5).astype(int)
    baseline_metrics = {
        "baseline_name": "ZScoreThresholdBaseline(|z|>2.5)",
        "precision": round(float(precision_score(y_test, z_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, z_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, z_pred, zero_division=0)), 4),
        "flagged_rate": round(float(np.mean(z_pred)), 4),
    }

    iso_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("model", IsolationForest(n_estimators=150, contamination=0.04, random_state=seed)),
        ]
    )
    iso_pipe.fit(X_train)
    raw_pred = iso_pipe.predict(X_test)
    iso_pred = (raw_pred == -1).astype(int)
    decision_scores = iso_pipe.named_steps["model"].decision_function(
        iso_pipe.named_steps["scaler"].transform(X_test)
    )

    test_metrics = {
        "precision": round(float(precision_score(y_test, iso_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, iso_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, iso_pred, zero_division=0)), 4),
        "flagged_rate": round(float(np.mean(iso_pred)), 4),
        "mean_decision_score": round(float(np.mean(decision_scores)), 4),
    }

    training_stats = _compute_training_stats(train_df, [], num_cols)
    feat_imp = [
        {"feature": col, "importance": round(1.0 / len(num_cols), 4), "std": 0.0, "normalized_share": round(1.0 / len(num_cols), 4)}
        for col in num_cols
    ]

    return {
        "algorithm_name": "IsolationForest",
        "hyperparameters": {"n_estimators": 150, "contamination": 0.04, "random_seed": seed},
        "feature_cols": num_cols,
        "metrics": test_metrics,
        "baseline_metrics": baseline_metrics,
        "comparison_summary": {
            "winner_selected_on": "unsupervised_f1_on_injected_test_anomalies",
            "beats_baseline": test_metrics["f1"] >= baseline_metrics["f1"],
            "f1_gain": round(test_metrics["f1"] - baseline_metrics["f1"], 4),
            "leakage_report": leakage_report,
        },
        "feature_importance": feat_imp,
        "training_stats": training_stats,
        "training_metadata": {
            "total_rows": len(raw),
            "train_rows": len(train_df),
            "val_rows": len(val_df),
            "test_rows": len(test_df),
            "delay_mean": round(delay_mean, 4),
            "delay_std": round(delay_std, 4),
            "provenance": SYNTHETIC_DATA_PROVENANCE,
        },
        "bundle": {
            "task_type": "ANOMALY_DETECTION",
            "model_kind": "anomaly",
            "algorithm_name": "IsolationForest",
            "pipeline": iso_pipe,
            "feature_cols": num_cols,
            "cat_cols": [],
            "num_cols": num_cols,
            "training_stats": training_stats,
            "feature_importance": feat_imp,
        },
    }


def train_and_register_model(
    db: Session,
    task_type: str,
    seed: int = 42,
    user_id: Optional[int] = None,
    custom_name: Optional[str] = None,
) -> MLModel:
    """Executes chronological training, baseline comparison, artifact hashing, and PostgreSQL registration.

    Newly trained models are ALWAYS registered as 'EVALUATED' (never auto-promoted to 'ACTIVE').
    """
    normalized_task = task_type.upper().strip()
    if normalized_task not in SUPPORTED_TASKS:
        raise ValueError(f"Unsupported training task '{task_type}'. Supported: {SUPPORTED_TASKS}")

    if normalized_task == "TRAIN_DELAY":
        df = add_cyclical_time_features(generate_train_movement_dataset(days=60, seed=seed))
        result = _train_regression_task(
            task_type="TRAIN_DELAY",
            df=df,
            time_col="event_timestamp",
            target_col="delay_minutes",
            cat_cols=["category", "priority", "track_section"],
            num_cols=[
                "hour",
                "day_of_week",
                "is_weekend",
                "is_peak_hour",
                "is_nocturnal",
                "scheduled_duration_min",
                "prior_hour_density",
                "active_maintenance_overlap",
                "sin_hour",
                "cos_hour",
            ],
            entity_key_cols=["train_number"],
            baseline_type="mean",
            seed=seed,
            min_clip=-4.0,
        )
    elif normalized_task == "TRAFFIC_DENSITY":
        df = add_cyclical_time_features(generate_traffic_density_series(days=60, bucket_minutes=60, seed=seed))
        result = _train_regression_task(
            task_type="TRAFFIC_DENSITY",
            df=df,
            time_col="bucket_timestamp",
            target_col="movement_count",
            cat_cols=["track_section"],
            num_cols=[
                "hour",
                "day_of_week",
                "is_weekend",
                "lag_1",
                "lag_2",
                "lag_prev_day",
                "rolling_mean_4",
                "sin_hour",
                "cos_hour",
            ],
            entity_key_cols=["track_section"],
            baseline_type="seasonal_naive",
            seed=seed,
            min_clip=0.0,
        )
    elif normalized_task == "MAINTENANCE_IMPACT":
        df = add_cyclical_time_features(generate_maintenance_impact_dataset(n_events=360, seed=seed))
        df["hour"] = df["start_hour"]
        df = add_cyclical_time_features(df)
        result = _train_regression_task(
            task_type="MAINTENANCE_IMPACT",
            df=df,
            time_col="event_timestamp",
            target_col="observed_cumulative_delay_minutes",
            cat_cols=["track_section_id"],
            num_cols=[
                "start_hour",
                "duration_minutes",
                "is_peak_hour",
                "scheduled_trains_in_window",
                "high_priority_trains_in_window",
                "existing_blocks_overlap",
                "historical_section_density",
                "sin_hour",
                "cos_hour",
            ],
            entity_key_cols=["track_section_id"],
            baseline_type="phase3_heuristic",
            seed=seed,
            min_clip=0.0,
        )
    elif normalized_task == "DISRUPTION_RISK":
        result = _train_disruption_risk(seed=seed)
    else:
        result = _train_anomaly_detection(seed=seed)

    # Determine monotonic version number for this task
    existing_count = db.query(MLModel).filter(MLModel.task_type == normalized_task).count()
    version_str = f"v{existing_count + 1}.0.0"
    model_uid = f"ML-{normalized_task[:6]}-{uuid.uuid4().hex[:8].upper()}"
    filename = f"{model_uid}.joblib"
    rel_path, sha256_hex = save_secure_artifact(result["bundle"], filename)

    model_record = MLModel(
        model_uid=model_uid,
        task_type=normalized_task,
        model_name=custom_name or f"{normalized_task.replace('_', ' ').title()} ({result['algorithm_name']})",
        algorithm_name=result["algorithm_name"],
        model_version=version_str,
        status="EVALUATED",
        data_source_type="SYNTHETIC_EXPERIMENT",
        classification_badge="SYNTHETIC-DATA-BASED EXPERIMENT",
        dataset_uid=None,
        random_seed=seed,
        feature_list_json=result["feature_cols"],
        hyperparameters_json=result["hyperparameters"],
        training_metadata_json=result["training_metadata"],
        metrics_json=result["metrics"],
        baseline_metrics_json=result["baseline_metrics"],
        comparison_summary_json=result["comparison_summary"],
        feature_importance_json=result["feature_importance"],
        training_stats_json=result["training_stats"],
        artifact_path=rel_path,
        artifact_sha256=sha256_hex,
        created_by_id=user_id,
    )
    db.add(model_record)
    db.flush()

    record_audit_log(
        db=db,
        action="ML_MODEL_TRAINED",
        entity_type="ml_models",
        entity_id=model_uid,
        user_id=user_id,
        details={
            "task_type": normalized_task,
            "algorithm": result["algorithm_name"],
            "status": "EVALUATED",
            "classification": "SYNTHETIC-DATA-BASED EXPERIMENT",
            "sha256_prefix": sha256_hex[:12],
        },
    )
    db.commit()
    db.refresh(model_record)
    return model_record
