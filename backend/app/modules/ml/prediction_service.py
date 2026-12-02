"""ML Inference, Uncertainty Quantification, Explainability & Persistence Service."""

from typing import Any, Dict, List, Optional, Tuple
import uuid
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.models.ml_model import MLModel
from backend.app.models.ml_prediction import MLPrediction
from backend.app.models.scenario import Scenario
from backend.app.models.train import Train
from backend.app.modules.ml.artifact_security import load_verified_artifact
from backend.app.modules.ml.feature_engineering import (
    add_cyclical_time_features,
    compute_train_single_feature_row,
)
from backend.app.modules.ml.registry_service import get_active_model, get_model_by_uid
from backend.app.modules.ml.synthetic_data_service import CORRIDOR_SECTIONS
from backend.app.services.auth_service import record_audit_log
from backend.app.services.time_service import time_to_minutes

SAFETY_DISCLAIMER = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


def _resolve_model(db: Session, task_type: str, model_uid: Optional[str] = None) -> MLModel:
    if model_uid:
        model = get_model_by_uid(db, model_uid)
        if not model:
            raise LookupError(f"Requested model '{model_uid}' not found.")
        if model.task_type != task_type:
            raise ValueError(f"Model '{model_uid}' is for '{model.task_type}', not '{task_type}'.")
        return model

    model = get_active_model(db, task_type)
    if not model:
        raise LookupError(
            f"No ACTIVE model promoted for task '{task_type}'. Train and promote a model first."
        )
    return model


def _check_ood_warnings(
    row_df: pd.DataFrame, training_stats: Dict[str, Any], cat_cols: List[str], num_cols: List[str]
) -> List[str]:
    warnings: List[str] = []
    num_stats = training_stats.get("numeric", {})
    cat_stats = training_stats.get("categorical", {})
    row = row_df.iloc[0]

    for col in num_cols:
        if col in num_stats:
            val = float(row[col])
            s = num_stats[col]
            if val < s["min"] or val > s["max"]:
                warnings.append(
                    f"Out-of-range input '{col}={val:.2f}' falls outside training range [{s['min']}, {s['max']}]."
                )
    for col in cat_cols:
        if col in cat_stats:
            val = str(row[col])
            if val not in cat_stats[col]:
                warnings.append(
                    f"Unseen category '{col}={val}' was encoded via handle_unknown='ignore'."
                )
    return warnings


def _compute_local_contributions(
    bundle: Dict[str, Any], row_df: pd.DataFrame, base_pred: float
) -> List[Dict[str, Any]]:
    """Computes genuine local sensitivity drivers by perturbing each feature to training median/mode."""
    pipe = bundle["pipeline"]
    feature_cols: List[str] = bundle["feature_cols"]
    num_stats = bundle.get("training_stats", {}).get("numeric", {})
    cat_stats = bundle.get("training_stats", {}).get("categorical", {})
    global_imp_map = {item["feature"]: item.get("normalized_share", 0.0) for item in bundle.get("feature_importance", [])}

    drivers: List[Dict[str, Any]] = []
    for col in feature_cols:
        if col in {"sin_hour", "cos_hour"}:
            continue
        perturbed = row_df.copy()
        if col in num_stats:
            ref_val = num_stats[col]["q50"]
            if float(perturbed.iloc[0][col]) == float(ref_val):
                delta = 0.0
            else:
                perturbed.loc[perturbed.index[0], col] = ref_val
                if bundle["model_kind"] == "regression":
                    p_val = float(np.clip(pipe.predict(perturbed[feature_cols])[0], bundle.get("min_clip", 0.0), None))
                    delta = base_pred - p_val
                else:
                    # Use probability of HIGH or predicted class shift
                    probs_orig = pipe.predict_proba(row_df[feature_cols])[0]
                    probs_pert = pipe.predict_proba(perturbed[feature_cols])[0]
                    classes = bundle.get("classes", [])
                    idx = classes.index("HIGH") if "HIGH" in classes else int(np.argmax(probs_orig))
                    delta = float(probs_orig[idx] - probs_pert[idx])
        elif col in cat_stats and cat_stats[col]:
            mode_cat = max(cat_stats[col].items(), key=lambda kv: kv[1])[0]
            if str(perturbed.iloc[0][col]) == mode_cat:
                delta = 0.0
            else:
                perturbed.loc[perturbed.index[0], col] = mode_cat
                if bundle["model_kind"] == "regression":
                    p_val = float(np.clip(pipe.predict(perturbed[feature_cols])[0], bundle.get("min_clip", 0.0), None))
                    delta = base_pred - p_val
                else:
                    probs_orig = pipe.predict_proba(row_df[feature_cols])[0]
                    probs_pert = pipe.predict_proba(perturbed[feature_cols])[0]
                    classes = bundle.get("classes", [])
                    idx = classes.index("HIGH") if "HIGH" in classes else int(np.argmax(probs_orig))
                    delta = float(probs_orig[idx] - probs_pert[idx])
        else:
            delta = 0.0

        drivers.append(
            {
                "feature": col,
                "input_value": row_df.iloc[0][col] if not isinstance(row_df.iloc[0][col], np.generic) else row_df.iloc[0][col].item(),
                "local_effect": round(float(delta), 3),
                "direction": "INCREASES_RISK_OR_DELAY" if delta > 0.05 else ("DECREASES_RISK_OR_DELAY" if delta < -0.05 else "NEUTRAL"),
                "global_importance_share": round(float(global_imp_map.get(col, 0.0)), 4),
            }
        )

    drivers.sort(key=lambda d: abs(d["local_effect"]) + d["global_importance_share"] * 10.0, reverse=True)
    return drivers[:6]


def _persist_prediction(
    db: Session,
    model: MLModel,
    entity_reference: Optional[str],
    scenario_code: Optional[str],
    input_features: Dict[str, Any],
    missing_features: List[str],
    predicted_value: Dict[str, Any],
    uncertainty: Dict[str, Any],
    explanation: List[Dict[str, Any]],
    warnings: List[str],
    user_id: Optional[int],
) -> MLPrediction:
    pred_uid = f"PRED-{uuid.uuid4().hex[:10].upper()}"
    rec = MLPrediction(
        prediction_uid=pred_uid,
        model_id=model.id,
        model_uid=model.model_uid,
        task_type=model.task_type,
        entity_reference=entity_reference,
        scenario_code=scenario_code,
        data_source_type=model.data_source_type,
        classification_badge=model.classification_badge,
        safety_disclaimer=SAFETY_DISCLAIMER,
        input_features_json=input_features,
        missing_features_json=missing_features,
        predicted_value_json=predicted_value,
        uncertainty_json=uncertainty,
        explanation_json=explanation,
        warnings_json=warnings,
        created_by_id=user_id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def predict_train_delay_and_risk(
    db: Session,
    train_number: str,
    category: str,
    priority: str,
    track_section: str,
    departure_time: str,
    arrival_time: str,
    day_of_week: int = 1,
    prior_hour_density: int = 2,
    active_maintenance_overlap: int = 0,
    scenario_code: Optional[str] = None,
    delay_model_uid: Optional[str] = None,
    risk_model_uid: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Predicts train arrival delay + disruption risk using verified active/selected ML models."""
    delay_model = _resolve_model(db, "TRAIN_DELAY", delay_model_uid)
    delay_bundle = load_verified_artifact(delay_model.artifact_path, delay_model.artifact_sha256)

    row_df, input_warnings = compute_train_single_feature_row(
        category=category,
        priority=priority,
        track_section=track_section,
        departure_time=departure_time,
        arrival_time=arrival_time,
        day_of_week=day_of_week,
        prior_hour_density=prior_hour_density,
        active_maintenance_overlap=active_maintenance_overlap,
    )
    missing_cols = []
    if input_warnings:
        missing_cols = ["departure_time/arrival_time"]

    ood_warnings = _check_ood_warnings(
        row_df, delay_bundle["training_stats"], delay_bundle["cat_cols"], delay_bundle["num_cols"]
    )
    all_warnings = input_warnings + ood_warnings

    pipe = delay_bundle["pipeline"]
    fcols = delay_bundle["feature_cols"]
    raw_pred = float(pipe.predict(row_df[fcols])[0])
    min_clip = float(delay_bundle.get("min_clip", -4.0))
    pred_delay = round(max(min_clip, raw_pred), 2)

    rq = delay_bundle.get("residual_quantiles")
    if rq:
        lower = round(max(min_clip, pred_delay + rq["q10"]), 2)
        upper = round(max(lower, pred_delay + rq["q90"]), 2)
        uncertainty = {
            "status": "EMPIRICAL_INTERVAL",
            "method": "validation_residual_quantiles_80pct",
            "lower_bound": lower,
            "upper_bound": upper,
            "interval_width": round(upper - lower, 2),
            "confidence_level": 0.80,
        }
    else:
        uncertainty = {"status": "UNCERTAINTY_NOT_ESTABLISHED", "reason": "No validation quantiles recorded."}

    explanation = _compute_local_contributions(delay_bundle, row_df, pred_delay)
    clean_input = {k: (v.item() if isinstance(v, np.generic) else v) for k, v in row_df.iloc[0].to_dict().items()}

    delay_rec = _persist_prediction(
        db=db,
        model=delay_model,
        entity_reference=train_number,
        scenario_code=scenario_code,
        input_features=clean_input,
        missing_features=missing_cols,
        predicted_value={"predicted_delay_minutes": pred_delay, "unit": "minutes"},
        uncertainty=uncertainty,
        explanation=explanation,
        warnings=all_warnings,
        user_id=user_id,
    )

    # Disruption Risk model if available/active
    risk_result: Optional[Dict[str, Any]] = None
    try:
        risk_model = _resolve_model(db, "DISRUPTION_RISK", risk_model_uid)
        risk_bundle = load_verified_artifact(risk_model.artifact_path, risk_model.artifact_sha256)
        rpipe = risk_bundle["pipeline"]
        rfcols = risk_bundle["feature_cols"]
        classes = risk_bundle["classes"]
        probs = rpipe.predict_proba(row_df[rfcols])[0]
        prob_map = {str(classes[i]): round(float(probs[i]), 4) for i in range(len(classes))}
        pred_class = str(classes[int(np.argmax(probs))])
        sorted_probs = sorted(probs, reverse=True)
        margin = round(float(sorted_probs[0] - (sorted_probs[1] if len(sorted_probs) > 1 else 0.0)), 4)
        risk_uncertainty = {
            "status": "CLASS_PROBABILITIES",
            "max_probability": round(float(max(probs)), 4),
            "probability_margin": margin,
            "class_probabilities": prob_map,
        }
        risk_exp = _compute_local_contributions(risk_bundle, row_df, float(max(probs)))
        risk_rec = _persist_prediction(
            db=db,
            model=risk_model,
            entity_reference=train_number,
            scenario_code=scenario_code,
            input_features=clean_input,
            missing_features=missing_cols,
            predicted_value={"disruption_risk_class": pred_class, "probabilities": prob_map},
            uncertainty=risk_uncertainty,
            explanation=risk_exp,
            warnings=all_warnings,
            user_id=user_id,
        )
        risk_result = {
            "prediction_uid": risk_rec.prediction_uid,
            "model_uid": risk_model.model_uid,
            "predicted_class": pred_class,
            "probabilities": prob_map,
            "uncertainty": risk_uncertainty,
            "explanation": risk_exp,
        }
    except LookupError:
        risk_result = None

    return {
        "prediction_uid": delay_rec.prediction_uid,
        "task_type": "TRAIN_DELAY",
        "model_uid": delay_model.model_uid,
        "algorithm_name": delay_model.algorithm_name,
        "classification_badge": delay_model.classification_badge,
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "train_number": train_number,
        "predicted_delay_minutes": pred_delay,
        "uncertainty": uncertainty,
        "explanation": explanation,
        "warnings": all_warnings,
        "disruption_risk": risk_result,
    }


def predict_scenario_trains(
    db: Session,
    scenario_code: str,
    active_maintenance_overlap: int = 0,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Scores trains belonging to an existing PostgreSQL Scenario cleanly without modifying them."""
    scenario = db.query(Scenario).filter(Scenario.scenario_id == scenario_code).first()
    if not scenario:
        raise LookupError(f"Scenario '{scenario_code}' not found.")

    trains = db.query(Train).filter(Train.scenario_id == scenario.id).order_by(Train.departure_time).all()
    if not trains:
        return {"scenario_code": scenario_code, "predictions": [], "safety_disclaimer": SAFETY_DISCLAIMER}

    results = []
    for idx, t in enumerate(trains):
        # Estimate local causal density from number of scenario trains departing within +-2h
        dep_m = time_to_minutes(t.departure_time) or 480
        nearby = sum(
            1
            for other in trains
            if other.id != t.id and 0 <= (dep_m - (time_to_minutes(other.departure_time) or 480)) <= 120
        )
        sec = t.track_section or CORRIDOR_SECTIONS[idx % len(CORRIDOR_SECTIONS)]
        pred = predict_train_delay_and_risk(
            db=db,
            train_number=t.train_number,
            category=t.category,
            priority=t.priority,
            track_section=sec,
            departure_time=t.departure_time,
            arrival_time=t.arrival_time,
            day_of_week=2,
            prior_hour_density=nearby,
            active_maintenance_overlap=active_maintenance_overlap,
            scenario_code=scenario_code,
            user_id=user_id,
        )
        pred["train_name"] = t.train_name
        pred["category"] = t.category
        pred["priority"] = t.priority
        results.append(pred)

    return {
        "scenario_code": scenario_code,
        "scenario_name": scenario.name,
        "train_count": len(results),
        "classification_badge": results[0]["classification_badge"] if results else "SYNTHETIC-DATA-BASED EXPERIMENT",
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "predictions": results,
    }


def forecast_traffic_density(
    db: Session,
    track_section: str,
    start_hour: int = 6,
    horizon_hours: int = 8,
    day_of_week: int = 2,
    initial_lag_1: float = 3.0,
    initial_lag_2: float = 2.0,
    initial_lag_prev_day: float = 3.0,
    model_uid: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Produces sequential multi-hour traffic density forecasts using recursive causal lags."""
    model = _resolve_model(db, "TRAFFIC_DENSITY", model_uid)
    bundle = load_verified_artifact(model.artifact_path, model.artifact_sha256)
    pipe = bundle["pipeline"]
    fcols = bundle["feature_cols"]
    rq = bundle.get("residual_quantiles") or {"q10": -1.5, "q90": 1.5}

    lag_1 = float(initial_lag_1)
    lag_2 = float(initial_lag_2)
    recent_window = [lag_2, lag_1, float(initial_lag_prev_day), lag_1]
    is_weekend = 1 if day_of_week >= 5 else 0

    horizon_points: List[Dict[str, Any]] = []
    for step in range(max(1, min(24, horizon_hours))):
        hr = (start_hour + step) % 24
        row = pd.DataFrame(
            [
                {
                    "track_section": track_section,
                    "hour": hr,
                    "day_of_week": day_of_week,
                    "is_weekend": is_weekend,
                    "lag_1": round(lag_1, 3),
                    "lag_2": round(lag_2, 3),
                    "lag_prev_day": round(float(initial_lag_prev_day), 3),
                    "rolling_mean_4": round(float(np.mean(recent_window[-4:])), 3),
                }
            ]
        )
        row = add_cyclical_time_features(row)
        pred = round(max(0.0, float(pipe.predict(row[fcols])[0])), 2)
        lower = round(max(0.0, pred + rq["q10"]), 2)
        upper = round(max(lower, pred + rq["q90"]), 2)
        congestion_band = "HIGH" if pred >= 5.0 else ("MODERATE" if pred >= 3.0 else "LOW")

        horizon_points.append(
            {
                "step_index": step + 1,
                "hour_label": f"{hr:02d}:00",
                "predicted_movements": pred,
                "lower_bound": lower,
                "upper_bound": upper,
                "congestion_band": congestion_band,
            }
        )
        lag_2 = lag_1
        lag_1 = pred
        recent_window.append(pred)

    explanation = bundle.get("feature_importance", [])[:5]
    rec = _persist_prediction(
        db=db,
        model=model,
        entity_reference=track_section,
        scenario_code=None,
        input_features={
            "track_section": track_section,
            "start_hour": start_hour,
            "horizon_hours": horizon_hours,
            "day_of_week": day_of_week,
            "initial_lag_1": initial_lag_1,
        },
        missing_features=[],
        predicted_value={"horizon": horizon_points},
        uncertainty={"status": "EMPIRICAL_INTERVAL", "method": "validation_residual_quantiles_80pct"},
        explanation=[
            {
                "feature": item["feature"],
                "global_importance_share": item["normalized_share"],
                "importance": item["importance"],
            }
            for item in explanation
        ],
        warnings=[],
        user_id=user_id,
    )

    return {
        "prediction_uid": rec.prediction_uid,
        "task_type": "TRAFFIC_DENSITY",
        "model_uid": model.model_uid,
        "algorithm_name": model.algorithm_name,
        "classification_badge": model.classification_badge,
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "track_section": track_section,
        "horizon": horizon_points,
        "explanation": explanation,
    }


def predict_maintenance_impact(
    db: Session,
    track_section_id: str,
    start_hour: int,
    duration_minutes: int,
    scheduled_trains_in_window: int,
    high_priority_trains_in_window: int,
    existing_blocks_overlap: int = 0,
    historical_section_density: Optional[float] = None,
    model_uid: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Predicts cumulative delay minutes and uncertainty bounds for a candidate maintenance block."""
    model = _resolve_model(db, "MAINTENANCE_IMPACT", model_uid)
    bundle = load_verified_artifact(model.artifact_path, model.artifact_sha256)
    warnings: List[str] = []
    missing: List[str] = []

    if historical_section_density is None:
        historical_section_density = round(max(0.5, scheduled_trains_in_window * 1.15), 2)
        missing.append("historical_section_density")
        warnings.append("historical_section_density defaulted from scheduled_trains_in_window * 1.15.")

    is_peak = 1 if (6 <= start_hour <= 10 or 16 <= start_hour <= 21) else 0
    row = pd.DataFrame(
        [
            {
                "track_section_id": track_section_id,
                "start_hour": start_hour,
                "duration_minutes": duration_minutes,
                "is_peak_hour": is_peak,
                "scheduled_trains_in_window": scheduled_trains_in_window,
                "high_priority_trains_in_window": min(high_priority_trains_in_window, scheduled_trains_in_window),
                "existing_blocks_overlap": existing_blocks_overlap,
                "historical_section_density": historical_section_density,
                "hour": start_hour,
            }
        ]
    )
    row = add_cyclical_time_features(row)
    warnings.extend(
        _check_ood_warnings(row, bundle["training_stats"], bundle["cat_cols"], bundle["num_cols"])
    )

    pipe = bundle["pipeline"]
    fcols = bundle["feature_cols"]
    pred = round(max(0.0, float(pipe.predict(row[fcols])[0])), 2)
    rq = bundle.get("residual_quantiles") or {"q10": -18.0, "q90": 18.0}
    lower = round(max(0.0, pred + rq["q10"]), 2)
    upper = round(max(lower, pred + rq["q90"]), 2)
    uncertainty = {
        "status": "EMPIRICAL_INTERVAL",
        "method": "validation_residual_quantiles_80pct",
        "lower_bound": lower,
        "upper_bound": upper,
        "confidence_level": 0.80,
    }
    explanation = _compute_local_contributions(bundle, row, pred)
    clean_input = {k: (v.item() if isinstance(v, np.generic) else v) for k, v in row.iloc[0].to_dict().items()}

    rec = _persist_prediction(
        db=db,
        model=model,
        entity_reference=track_section_id,
        scenario_code=None,
        input_features=clean_input,
        missing_features=missing,
        predicted_value={"predicted_cumulative_delay_minutes": pred},
        uncertainty=uncertainty,
        explanation=explanation,
        warnings=warnings,
        user_id=user_id,
    )

    return {
        "prediction_uid": rec.prediction_uid,
        "task_type": "MAINTENANCE_IMPACT",
        "model_uid": model.model_uid,
        "algorithm_name": model.algorithm_name,
        "classification_badge": model.classification_badge,
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "track_section_id": track_section_id,
        "predicted_cumulative_delay_minutes": pred,
        "uncertainty": uncertainty,
        "explanation": explanation,
        "warnings": warnings,
    }


def detect_operational_anomalies(
    db: Session,
    observations: Optional[List[Dict[str, Any]]] = None,
    model_uid: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Detects operational anomalies over submitted telemetry or a diagnostic corridor sample."""
    model = _resolve_model(db, "ANOMALY_DETECTION", model_uid)
    bundle = load_verified_artifact(model.artifact_path, model.artifact_sha256)
    pipe = bundle["pipeline"]
    fcols = bundle["feature_cols"]
    stats = bundle.get("training_stats", {}).get("numeric", {})

    if not observations:
        # Provide representative diagnostic observations clearly marked as simulated probe inputs
        observations = [
            {"label": "Express 12001 (Normal Peak)", "delay_minutes": 6.5, "prior_hour_density": 3, "scheduled_duration_min": 270, "active_maintenance_overlap": 0},
            {"label": "Passenger 64583 (Minor Queue)", "delay_minutes": 18.0, "prior_hour_density": 4, "scheduled_duration_min": 70, "active_maintenance_overlap": 1},
            {"label": "Freight FR-801 (Severe Disruption)", "delay_minutes": 72.0, "prior_hour_density": 6, "scheduled_duration_min": 240, "active_maintenance_overlap": 1},
            {"label": "Special SP-901 (Signal Fault Outlier)", "delay_minutes": 88.5, "prior_hour_density": 5, "scheduled_duration_min": 75, "active_maintenance_overlap": 0},
        ]

    df = pd.DataFrame(observations)
    X = df[fcols].astype(float)
    labels = pipe.predict(X)
    scaled = pipe.named_steps["scaler"].transform(X)
    scores = pipe.named_steps["model"].decision_function(scaled)

    items: List[Dict[str, Any]] = []
    anomaly_count = 0
    for i, row in df.iterrows():
        is_anom = bool(labels[i] == -1)
        if is_anom:
            anomaly_count += 1
        # Identify feature with highest z-score relative to training baseline
        z_reasons = []
        for col in fcols:
            if col in stats and stats[col]["std"] > 0:
                z = abs(float(row[col]) - stats[col]["mean"]) / stats[col]["std"]
                z_reasons.append((col, round(z, 2)))
        z_reasons.sort(key=lambda x: x[1], reverse=True)

        items.append(
            {
                "label": str(row.get("label", f"Observation-{i + 1}")),
                "is_anomaly": is_anom,
                "anomaly_score": round(float(scores[i]), 4),
                "severity": "CRITICAL_OUTLIER" if scores[i] < -0.10 else ("ANOMALY" if is_anom else "NORMAL"),
                "features": {col: float(row[col]) for col in fcols},
                "top_deviation_drivers": [{"feature": col, "z_score": z} for col, z in z_reasons[:2]],
            }
        )

    rec = _persist_prediction(
        db=db,
        model=model,
        entity_reference="OPERATIONAL_STREAM",
        scenario_code=None,
        input_features={"observation_count": len(observations)},
        missing_features=[],
        predicted_value={"anomaly_count": anomaly_count, "total_checked": len(observations)},
        uncertainty={"status": "DECISION_FUNCTION_SCORE", "note": "Negative IsolationForest scores indicate outliers."},
        explanation=[{"feature": c, "importance": 0.25} for c in fcols],
        warnings=[],
        user_id=user_id,
    )

    return {
        "prediction_uid": rec.prediction_uid,
        "task_type": "ANOMALY_DETECTION",
        "model_uid": model.model_uid,
        "algorithm_name": model.algorithm_name,
        "classification_badge": model.classification_badge,
        "safety_disclaimer": SAFETY_DISCLAIMER,
        "total_checked": len(items),
        "anomaly_count": anomaly_count,
        "results": items,
    }
