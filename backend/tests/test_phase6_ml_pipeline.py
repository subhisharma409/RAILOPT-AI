"""Phase 6 Core ML Pipeline, Leakage Prevention, Security, Heuristics & Phase 5 Adapter Tests."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
import pytest

from backend.app.modules.ml.artifact_security import (
    ArtifactSecurityError,
    MODEL_STORAGE_ROOT,
    load_verified_artifact,
    save_secure_artifact,
    validate_safe_artifact_path,
)
from backend.app.modules.ml.feature_engineering import (
    DataLeakageError,
    assess_data_sufficiency,
    chronological_train_val_test_split,
    verify_no_temporal_leakage,
)
from backend.app.modules.ml.monitoring_service import evaluate_model_monitoring, record_actual_outcome
from backend.app.modules.ml.prediction_service import (
    detect_operational_anomalies,
    forecast_traffic_density,
    predict_maintenance_impact,
    predict_train_delay_and_risk,
)
from backend.app.modules.ml.predictive_maintenance_service import compute_predictive_maintenance_indicators
from backend.app.modules.ml.registry_service import archive_model, get_active_model, promote_model
from backend.app.modules.ml.synthetic_data_service import generate_train_movement_dataset
from backend.app.modules.ml.training_service import train_and_register_model
from backend.app.modules.optimization.optimization_orchestrator import optimization_orchestrator
from backend.app.schemas.optimization import OptimizationRunRequest, OptimizationTaskInput
from backend.app.models.user import User


def test_chronological_split_and_leakage_rejection():
    """Ensures temporal order is preserved and future/target leakage raises DataLeakageError."""
    df = generate_train_movement_dataset(days=20, seed=42)
    train_df, val_df, test_df = chronological_train_val_test_split(df, "event_timestamp")
    assert train_df["event_timestamp"].max() < val_df["event_timestamp"].min()
    assert val_df["event_timestamp"].max() < test_df["event_timestamp"].min()

    # Target leakage inside feature_cols must raise
    with pytest.raises(DataLeakageError):
        verify_no_temporal_leakage(
            train_df,
            val_df,
            test_df,
            "event_timestamp",
            "delay_minutes",
            ["hour", "delay_minutes"],
        )

    # Disordered timestamp leakage across train/val boundary must raise
    bad_val = val_df.copy()
    bad_val.iloc[0, bad_val.columns.get_loc("event_timestamp")] = train_df["event_timestamp"].min()
    with pytest.raises(DataLeakageError):
        verify_no_temporal_leakage(
            train_df, bad_val, test_df, "event_timestamp", "delay_minutes", ["hour"]
        )


def test_artifact_security_containment_and_tamper_detection():
    """Rejects path traversal and modified .joblib SHA-256 mismatch before deserialization."""
    with pytest.raises(ArtifactSecurityError):
        validate_safe_artifact_path("../../etc/passwd")

    with pytest.raises(ArtifactSecurityError):
        save_secure_artifact({"pipeline": "dummy"}, "sub/evil.joblib")

    bundle = {"pipeline": {"dummy": True}}
    rel_path, sha256 = save_secure_artifact(bundle, "test_security_check.joblib")
    try:
        loaded = load_verified_artifact(rel_path, sha256)
        assert loaded["pipeline"]["dummy"] is True

        # Tamper artifact bytes on disk -> must raise ArtifactSecurityError
        target_file = MODEL_STORAGE_ROOT / "test_security_check.joblib"
        with open(target_file, "ab") as f:
            f.write(b"TAMPERED_BYTES")

        with pytest.raises(ArtifactSecurityError):
            load_verified_artifact(rel_path, sha256)
    finally:
        cleanup = MODEL_STORAGE_ROOT / "test_security_check.joblib"
        if cleanup.exists():
            cleanup.unlink()


def test_sufficiency_and_predictive_maintenance_honesty(db_session):
    """Confirms historical insufficiency and predictive maintenance failure boundary are honestly reported."""
    suf = assess_data_sufficiency(db_session)
    assert "historical_vs_synthetic_policy" in suf
    tasks = {t["prediction_task"]: t for t in suf["tasks"]}
    assert tasks["TRAIN_DELAY"]["historical_status"] == "INSUFFICIENT_DATA"
    assert tasks["TRAIN_DELAY"]["synthetic_experiment_supported"] is True
    assert tasks["PREDICTIVE_MAINTENANCE"]["synthetic_experiment_supported"] is False

    ind = compute_predictive_maintenance_indicators(db_session)
    assert ind["failure_prediction_supported"] is False
    assert ind["status"] == "INSUFFICIENT_DATA"
    assert ind["classification_badge"] == "HEURISTIC INDICATOR"
    assert len(ind["section_indicators"]) >= 5


def test_end_to_end_training_promotion_prediction_monitoring_and_phase5(db_session):
    """Verifies all 5 ML tasks train deterministically, start EVALUATED, require promotion, and integrate into Phase 5."""
    # Ensure no active model -> prediction raises LookupError cleanly
    with pytest.raises(LookupError):
        predict_train_delay_and_risk(
            db=db_session,
            train_number="12001",
            category="Express",
            priority="High",
            track_section="SEC-NDLS-GZB-UP",
            departure_time="08:00",
            arrival_time="12:30",
        )

    admin_user = db_session.query(User).filter(User.username == "admin_01").first()
    uid = admin_user.id if admin_user else None

    trained = {}
    for task in ("TRAIN_DELAY", "TRAFFIC_DENSITY", "MAINTENANCE_IMPACT", "DISRUPTION_RISK", "ANOMALY_DETECTION"):
        m = train_and_register_model(db_session, task_type=task, seed=42, user_id=uid)
        assert m.status == "EVALUATED"  # Never auto-promoted
        assert m.classification_badge == "SYNTHETIC-DATA-BASED EXPERIMENT"
        assert m.comparison_summary_json["leakage_report"]["leakage_checks_passed"] is True
        trained[task] = m
        promote_model(db_session, m.model_uid, admin_user_id=uid)
        assert get_active_model(db_session, task).model_uid == m.model_uid

    # Predict delay + disruption risk (produces uncertainty intervals & explanations)
    pred1 = predict_train_delay_and_risk(
        db=db_session,
        train_number="12001",
        category="Express",
        priority="High",
        track_section="SEC-NDLS-GZB-UP",
        departure_time="08:00",
        arrival_time="12:30",
        prior_hour_density=4,
        active_maintenance_overlap=1,
        user_id=uid,
    )
    assert pred1["uncertainty"]["status"] == "EMPIRICAL_INTERVAL"
    assert pred1["uncertainty"]["lower_bound"] <= pred1["uncertainty"]["upper_bound"]
    assert pred1["disruption_risk"] is not None
    assert len(pred1["explanation"]) > 0

    # Forecast density & impact & anomalies
    dens = forecast_traffic_density(db_session, track_section="SEC-NDLS-GZB-UP", start_hour=7, horizon_hours=4)
    assert len(dens["horizon"]) == 4

    imp = predict_maintenance_impact(
        db_session, track_section_id="SEC-NDLS-GZB-UP", start_hour=8, duration_minutes=180,
        scheduled_trains_in_window=4, high_priority_trains_in_window=2,
    )
    assert imp["predicted_cumulative_delay_minutes"] >= 0.0

    anom = detect_operational_anomalies(db_session)
    assert anom["total_checked"] >= 4
    assert anom["anomaly_count"] >= 1

    # Drift monitoring & genuine post-hoc outcome recording
    mon_before = evaluate_model_monitoring(db_session, trained["TRAIN_DELAY"].model_uid)
    assert mon_before.post_hoc_metrics_json["status"] == "PENDING_ACTUAL_OUTCOMES"

    record_actual_outcome(db_session, pred1["prediction_uid"], actual_value=24.0, user_id=uid)
    mon_after = evaluate_model_monitoring(db_session, trained["TRAIN_DELAY"].model_uid)
    assert mon_after.actual_outcome_count == 1
    assert "post_hoc_mae" in mon_after.post_hoc_metrics_json

    # Phase 5 Integration: Hard constraints CANNOT be overridden by use_ai_predictions=True
    if admin_user:
        req_ai = OptimizationRunRequest(
            scenario_id="SCEN-01",
            solver_type="OR_TOOLS_CP_SAT",
            avoid_high_priority_trains=True,
            use_ai_predictions=True,
            tasks=[
                OptimizationTaskInput(
                    task_code="AI-HC-TEST-01",
                    title="AI Test Maintenance Block",
                    track_section_id="SEC-NDLS-GZB-UP",
                    requested_start_time="06:00",
                    duration_minutes=180,
                    priority="High",
                )
            ],
        )
        run_ai = optimization_orchestrator.run_optimization(db_session, req_ai, actor_user=admin_user)
        assert run_ai.ai_integration_json is not None
        assert run_ai.ai_integration_json["used_ai_predictions"] is True
        assert run_ai.ai_integration_json["hard_constraints_overridden"] is False
        # Selected candidate must satisfy all hard constraints and never hit high-priority trains
        sel = [c for c in run_ai.candidates if c.is_selected]
        for c in sel:
            assert c.is_feasible is True
            assert c.affected_high_priority_count == 0

    # Archive check
    archived = archive_model(db_session, trained["TRAIN_DELAY"].model_uid, admin_user_id=uid)
    assert archived.status == "ARCHIVED"
