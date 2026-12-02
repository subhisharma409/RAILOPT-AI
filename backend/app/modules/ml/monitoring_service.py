"""ML Drift Monitoring & Post-Hoc Actual Outcome Evaluation Service."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid
import numpy as np
from sqlalchemy.orm import Session

from backend.app.models.ml_model import MLModel
from backend.app.models.ml_monitoring_record import MLMonitoringRecord
from backend.app.models.ml_prediction import MLPrediction
from backend.app.modules.ml.registry_service import get_model_by_uid
from backend.app.services.auth_service import record_audit_log


def _compute_psi(expected_probs: List[float], bin_edges: List[float], observed_vals: np.ndarray) -> float:
    """Computes Population Stability Index (PSI) between training histogram and live predictions."""
    if len(bin_edges) < 3 or len(observed_vals) == 0:
        return 0.0
    counts, _ = np.histogram(observed_vals, bins=np.array(bin_edges))
    obs_probs = (counts + 0.5) / (counts.sum() + 0.5 * len(counts))
    exp = np.array(expected_probs, dtype=float)
    exp = np.clip(exp, 1e-4, 1.0)
    obs_probs = np.clip(obs_probs, 1e-4, 1.0)
    psi = float(np.sum((obs_probs - exp) * np.log(obs_probs / exp)))
    return round(psi, 4)


def record_actual_outcome(
    db: Session,
    prediction_uid: str,
    actual_value: Any,
    user_id: Optional[int] = None,
) -> MLPrediction:
    """Records a post-hoc actual outcome against a saved prediction and computes genuine error."""
    pred = db.query(MLPrediction).filter(MLPrediction.prediction_uid == prediction_uid).first()
    if not pred:
        raise LookupError(f"Prediction '{prediction_uid}' not found.")

    error_payload: Dict[str, Any] = {}
    pv = pred.predicted_value_json or {}
    if pred.task_type == "TRAIN_DELAY" and "predicted_delay_minutes" in pv:
        actual_num = float(actual_value)
        err = round(actual_num - float(pv["predicted_delay_minutes"]), 4)
        error_payload = {
            "signed_error": err,
            "abs_error": round(abs(err), 4),
            "squared_error": round(err ** 2, 4),
        }
    elif pred.task_type == "MAINTENANCE_IMPACT" and "predicted_cumulative_delay_minutes" in pv:
        actual_num = float(actual_value)
        err = round(actual_num - float(pv["predicted_cumulative_delay_minutes"]), 4)
        error_payload = {
            "signed_error": err,
            "abs_error": round(abs(err), 4),
            "squared_error": round(err ** 2, 4),
        }
    elif pred.task_type == "DISRUPTION_RISK" and "disruption_risk_class" in pv:
        actual_cls = str(actual_value).upper().strip()
        is_correct = actual_cls == str(pv["disruption_risk_class"]).upper()
        error_payload = {"is_correct": is_correct}
    else:
        error_payload = {"recorded_raw": True}

    pred.actual_outcome_json = {"actual_value": actual_value}
    pred.actual_error_json = error_payload
    pred.outcome_recorded_by_id = user_id
    pred.outcome_recorded_at = datetime.now(timezone.utc)

    record_audit_log(
        db=db,
        action="ML_ACTUAL_OUTCOME_RECORDED",
        entity_type="ml_predictions",
        entity_id=prediction_uid,
        user_id=user_id,
        details={"task_type": pred.task_type, "actual_value": actual_value, "error": error_payload},
    )
    db.commit()
    db.refresh(pred)
    return pred


def evaluate_model_monitoring(db: Session, model_uid: str) -> MLMonitoringRecord:
    """Computes live input drift (mean-shift Z & PSI), prediction drift, and post-hoc errors."""
    model: Optional[MLModel] = get_model_by_uid(db, model_uid)
    if not model:
        raise LookupError(f"Model '{model_uid}' not found.")

    preds = (
        db.query(MLPrediction)
        .filter(MLPrediction.model_id == model.id)
        .order_by(MLPrediction.created_at.desc())
        .limit(200)
        .all()
    )

    pred_count = len(preds)
    actual_rows = [p for p in preds if p.actual_outcome_json is not None]
    actual_count = len(actual_rows)
    alerts: List[str] = []

    if pred_count < 3:
        drift_status = "INSUFFICIENT_MONITORING_DATA"
        drift_metrics = {"note": f"Only {pred_count} prediction(s) recorded; min 3 required for drift statistics."}
        alerts.append("Collect at least 3 live predictions to compute input/prediction distribution drift.")
    else:
        num_stats = model.training_stats_json.get("numeric", {})
        feature_drift: Dict[str, Any] = {}
        max_psi = 0.0
        max_mean_shift_z = 0.0

        for feat, stats in num_stats.items():
            if feat in {"sin_hour", "cos_hour"}:
                continue
            vals = [
                float(p.input_features_json[feat])
                for p in preds
                if isinstance(p.input_features_json, dict) and feat in p.input_features_json
            ]
            if len(vals) >= 3:
                arr = np.array(vals, dtype=float)
                live_mean = float(np.mean(arr))
                mean_shift_z = round(abs(live_mean - stats["mean"]) / max(1e-4, stats["std"]), 4)
                psi = _compute_psi(stats.get("hist_probs", []), stats.get("hist_edges", []), arr)
                max_psi = max(max_psi, psi)
                max_mean_shift_z = max(max_mean_shift_z, mean_shift_z)
                feature_drift[feat] = {
                    "train_mean": stats["mean"],
                    "live_mean": round(live_mean, 4),
                    "mean_shift_z": mean_shift_z,
                    "psi": psi,
                }

        # Prediction drift check for numeric regression tasks
        pred_drift: Dict[str, Any] = {}
        t_sum = model.training_stats_json.get("target_summary", {})
        if "mean" in t_sum:
            p_vals = []
            for p in preds:
                pv = p.predicted_value_json or {}
                if "predicted_delay_minutes" in pv:
                    p_vals.append(float(pv["predicted_delay_minutes"]))
                elif "predicted_cumulative_delay_minutes" in pv:
                    p_vals.append(float(pv["predicted_cumulative_delay_minutes"]))
            if p_vals:
                live_p_mean = float(np.mean(p_vals))
                p_shift = round(abs(live_p_mean - t_sum["mean"]) / max(1.0, t_sum["std"]), 4)
                pred_drift = {
                    "train_target_mean": t_sum["mean"],
                    "live_pred_mean": round(live_p_mean, 4),
                    "prediction_shift_z": p_shift,
                }
                if p_shift > 1.5:
                    alerts.append(f"Prediction distribution shift detected (z={p_shift} > 1.5).")

        if max_psi >= 0.25 or max_mean_shift_z >= 1.5:
            drift_status = "WARNING_DATA_DRIFT"
            alerts.append(f"Input feature drift exceeded threshold (max_psi={max_psi}, max_z={max_mean_shift_z}).")
        elif pred_drift.get("prediction_shift_z", 0.0) > 1.5:
            drift_status = "WARNING_PREDICTION_DRIFT"
        else:
            drift_status = "NORMAL"

        drift_metrics = {
            "max_psi": max_psi,
            "max_mean_shift_z": max_mean_shift_z,
            "feature_drift": feature_drift,
            "prediction_drift": pred_drift,
        }

    # Genuine post-hoc metrics strictly from recorded outcomes
    if actual_count == 0:
        post_hoc_metrics = {
            "status": "PENDING_ACTUAL_OUTCOMES",
            "reason": "No actual observed outcomes recorded yet via monitoring feedback.",
        }
    else:
        abs_errs = [p.actual_error_json["abs_error"] for p in actual_rows if isinstance(p.actual_error_json, dict) and "abs_error" in p.actual_error_json]
        sq_errs = [p.actual_error_json["squared_error"] for p in actual_rows if isinstance(p.actual_error_json, dict) and "squared_error" in p.actual_error_json]
        cls_hits = [1 if p.actual_error_json.get("is_correct") else 0 for p in actual_rows if isinstance(p.actual_error_json, dict) and "is_correct" in p.actual_error_json]
        post_hoc_metrics = {"status": "COMPUTED", "sample_count": actual_count}
        if abs_errs:
            post_hoc_metrics["post_hoc_mae"] = round(float(np.mean(abs_errs)), 4)
            post_hoc_metrics["post_hoc_rmse"] = round(float(np.sqrt(np.mean(sq_errs))), 4)
        if cls_hits:
            post_hoc_metrics["post_hoc_accuracy"] = round(float(np.mean(cls_hits)), 4)

    record = MLMonitoringRecord(
        monitor_uid=f"MON-{uuid.uuid4().hex[:8].upper()}",
        model_id=model.id,
        model_uid=model.model_uid,
        task_type=model.task_type,
        prediction_count=pred_count,
        actual_outcome_count=actual_count,
        drift_status=drift_status,
        drift_metrics_json=drift_metrics,
        post_hoc_metrics_json=post_hoc_metrics,
        alerts_json=alerts,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
