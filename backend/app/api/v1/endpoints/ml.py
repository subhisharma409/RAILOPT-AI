"""Phase 6 Predictive Intelligence, Model Registry, Drift Monitoring & Optimization Integration API."""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.ml_prediction import MLPrediction
from backend.app.models.user import User
from backend.app.modules.ml.artifact_security import ArtifactSecurityError
from backend.app.modules.ml.feature_engineering import assess_data_sufficiency
from backend.app.modules.ml.monitoring_service import (
    evaluate_model_monitoring,
    record_actual_outcome,
)
from backend.app.modules.ml.prediction_service import (
    SAFETY_DISCLAIMER,
    detect_operational_anomalies,
    forecast_traffic_density,
    predict_maintenance_impact,
    predict_scenario_trains,
    predict_train_delay_and_risk,
)
from backend.app.modules.ml.predictive_maintenance_service import (
    compute_predictive_maintenance_indicators,
)
from backend.app.modules.ml.registry_service import (
    archive_model,
    get_model_by_uid,
    list_models,
    promote_model,
)
from backend.app.modules.ml.training_service import (
    SUPPORTED_TASKS,
    train_and_register_model,
)
from backend.app.modules.optimization.optimization_orchestrator import (
    OptimizationRequestError,
    optimization_orchestrator,
)
from backend.app.schemas.ml import (
    AnomalyDetectRequest,
    MLModelResponse,
    MLMonitoringResponse,
    MLPredictionRecordResponse,
    MaintenanceImpactPredictionRequest,
    OptimizationCompareRequest,
    RecordActualOutcomeRequest,
    ScenarioDelayPredictionRequest,
    TrafficDensityForecastRequest,
    TrainAllRequest,
    TrainDelayPredictionRequest,
    TrainModelRequest,
)
from backend.app.services.auth_service import require_roles

router = APIRouter()


@router.get("/data-sufficiency")
def get_ml_data_sufficiency(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
) -> Dict[str, Any]:
    """Audits PostgreSQL historical data sufficiency vs synthetic experiment support."""
    return assess_data_sufficiency(db)


@router.post("/train", response_model=MLModelResponse, status_code=status.HTTP_201_CREATED)
def train_ml_model(
    req: TrainModelRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Trains a reproducible chronological ML pipeline vs baselines and registers as EVALUATED."""
    try:
        return train_and_register_model(
            db=db,
            task_type=req.task_type,
            seed=req.seed,
            user_id=current_user.id,
            custom_name=req.custom_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/train-all-experiments", response_model=List[MLModelResponse], status_code=status.HTTP_201_CREATED)
def train_all_ml_experiments(
    req: TrainAllRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Trains all 5 Phase 6 experiment pipelines sequentially (all start as EVALUATED, requiring explicit promotion)."""
    models = []
    for task in SUPPORTED_TASKS:
        m = train_and_register_model(db=db, task_type=task, seed=req.seed, user_id=current_user.id)
        models.append(m)
    return models


@router.get("/models", response_model=List[MLModelResponse])
def get_registered_models(
    task_type: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    return list_models(db, task_type=task_type, status=status_filter)


@router.get("/models/{model_uid}", response_model=MLModelResponse)
def get_registered_model_detail(
    model_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    model = get_model_by_uid(db, model_uid)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Model '{model_uid}' not found.")
    return model


@router.post("/models/{model_uid}/promote", response_model=MLModelResponse)
def promote_registered_model(
    model_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Promotes a validated model to ACTIVE status for inference (ADMIN required)."""
    try:
        return promote_model(db, model_uid, admin_user_id=current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/models/{model_uid}/archive", response_model=MLModelResponse)
def archive_registered_model(
    model_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Archives a registered model (ADMIN required)."""
    try:
        return archive_model(db, model_uid, admin_user_id=current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/predict/train-delay")
def run_train_delay_prediction(
    req: TrainDelayPredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    try:
        return predict_train_delay_and_risk(
            db=db,
            train_number=req.train_number,
            category=req.category,
            priority=req.priority,
            track_section=req.track_section,
            departure_time=req.departure_time,
            arrival_time=req.arrival_time,
            day_of_week=req.day_of_week,
            prior_hour_density=req.prior_hour_density,
            active_maintenance_overlap=req.active_maintenance_overlap,
            scenario_code=req.scenario_code,
            delay_model_uid=req.delay_model_uid,
            risk_model_uid=req.risk_model_uid,
            user_id=current_user.id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ArtifactSecurityError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/predict/scenario-delays")
def run_scenario_delay_predictions(
    req: ScenarioDelayPredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    try:
        return predict_scenario_trains(
            db=db,
            scenario_code=req.scenario_code,
            active_maintenance_overlap=req.active_maintenance_overlap,
            user_id=current_user.id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ArtifactSecurityError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/predict/traffic-density")
def run_traffic_density_forecast(
    req: TrafficDensityForecastRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    try:
        return forecast_traffic_density(
            db=db,
            track_section=req.track_section,
            start_hour=req.start_hour,
            horizon_hours=req.horizon_hours,
            day_of_week=req.day_of_week,
            initial_lag_1=req.initial_lag_1,
            initial_lag_2=req.initial_lag_2,
            initial_lag_prev_day=req.initial_lag_prev_day,
            model_uid=req.model_uid,
            user_id=current_user.id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ArtifactSecurityError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/predict/maintenance-impact")
def run_maintenance_impact_prediction(
    req: MaintenanceImpactPredictionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    try:
        return predict_maintenance_impact(
            db=db,
            track_section_id=req.track_section_id,
            start_hour=req.start_hour,
            duration_minutes=req.duration_minutes,
            scheduled_trains_in_window=req.scheduled_trains_in_window,
            high_priority_trains_in_window=req.high_priority_trains_in_window,
            existing_blocks_overlap=req.existing_blocks_overlap,
            historical_section_density=req.historical_section_density,
            model_uid=req.model_uid,
            user_id=current_user.id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ArtifactSecurityError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/anomalies/detect")
def run_anomaly_detection(
    req: AnomalyDetectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    try:
        obs = [o.model_dump() for o in req.observations] if req.observations else None
        return detect_operational_anomalies(
            db=db,
            observations=obs,
            model_uid=req.model_uid,
            user_id=current_user.id,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ArtifactSecurityError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/predictive-maintenance/indicators")
def get_predictive_maintenance_indicators(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
) -> Dict[str, Any]:
    """Returns heuristic maintenance block intensity indicators alongside INSUFFICIENT_DATA failure notice."""
    return compute_predictive_maintenance_indicators(db)


@router.get("/predictions", response_model=List[MLPredictionRecordResponse])
def list_prediction_records(
    task_type: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    q = db.query(MLPrediction)
    if task_type:
        q = q.filter(MLPrediction.task_type == task_type.upper().strip())
    return q.order_by(MLPrediction.created_at.desc(), MLPrediction.id.desc()).limit(limit).all()


@router.post("/predictions/{prediction_uid}/actual-outcome", response_model=MLPredictionRecordResponse)
def submit_actual_outcome(
    prediction_uid: str,
    req: RecordActualOutcomeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER")),
):
    """Records genuine post-hoc actual outcome to compute actual prediction error."""
    try:
        return record_actual_outcome(db, prediction_uid, req.actual_value, user_id=current_user.id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/monitoring/{model_uid}", response_model=MLMonitoringResponse)
def get_model_monitoring_snapshot(
    model_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    try:
        return evaluate_model_monitoring(db, model_uid)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/compare-optimization")
def compare_baseline_vs_ai_optimization(
    req: OptimizationCompareRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
) -> Dict[str, Any]:
    """Runs Baseline Phase 5 (use_ai_predictions=False) vs Phase 6 AI-Assisted (use_ai_predictions=True)."""
    try:
        base_req = req.model_copy(update={"use_ai_predictions": False})
        ai_req = req.model_copy(update={"use_ai_predictions": True})

        base_run = optimization_orchestrator.run_optimization(db, base_req, actor_user=current_user)
        ai_run = optimization_orchestrator.run_optimization(db, ai_req, actor_user=current_user)

        base_sel = [c for c in base_run.candidates if c.is_selected]
        ai_sel = [c for c in ai_run.candidates if c.is_selected]

        base_windows = {c.task_code: f"{c.start_time}-{c.end_time}" for c in base_sel}
        ai_windows = {c.task_code: f"{c.start_time}-{c.end_time}" for c in ai_sel}

        base_delay = sum(c.estimated_delay_minutes for c in base_sel)
        ai_delay = sum(c.estimated_delay_minutes for c in ai_sel)
        base_affected = sum(c.affected_trains_count for c in base_sel)
        ai_affected = sum(c.affected_trains_count for c in ai_sel)

        return {
            "safety_disclaimer": SAFETY_DISCLAIMER,
            "hard_constraints_preserved": all(h.get("satisfied", True) for h in (ai_run.hard_constraints_json or [])),
            "slot_changed": base_windows != ai_windows,
            "baseline": {
                "run_uid": base_run.run_uid,
                "solver_status": base_run.solver_status,
                "objective_value": base_run.objective_value,
                "selected_windows": base_windows,
                "estimated_delay_minutes": base_delay,
                "affected_trains": base_affected,
            },
            "ai_assisted": {
                "run_uid": ai_run.run_uid,
                "solver_status": ai_run.solver_status,
                "objective_value": ai_run.objective_value,
                "selected_windows": ai_windows,
                "estimated_delay_minutes": ai_delay,
                "affected_trains": ai_affected,
                "ai_integration": ai_run.ai_integration_json,
            },
            "deltas": {
                "delay_delta_minutes": ai_delay - base_delay,
                "affected_trains_delta": ai_affected - base_affected,
                "objective_delta": round((ai_run.objective_value or 0.0) - (base_run.objective_value or 0.0), 4),
            },
        }
    except OptimizationRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
