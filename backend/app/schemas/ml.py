"""Pydantic schemas for Phase 6 Predictive Intelligence & ML Operations APIs."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field
from backend.app.schemas.optimization import OptimizationRunRequest


class TrainModelRequest(BaseModel):
    task_type: str = Field(
        ...,
        description="TRAIN_DELAY, TRAFFIC_DENSITY, MAINTENANCE_IMPACT, DISRUPTION_RISK, or ANOMALY_DETECTION",
    )
    seed: int = Field(default=42, ge=0, le=999999)
    custom_name: Optional[str] = Field(None, max_length=128)


class TrainAllRequest(BaseModel):
    seed: int = Field(default=42, ge=0, le=999999)


class MLModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_uid: str
    task_type: str
    model_name: str
    algorithm_name: str
    model_version: str
    status: str
    data_source_type: str
    classification_badge: str
    dataset_uid: Optional[str] = None
    random_seed: int
    feature_list_json: List[str]
    hyperparameters_json: Dict[str, Any]
    training_metadata_json: Dict[str, Any]
    metrics_json: Dict[str, Any]
    baseline_metrics_json: Dict[str, Any]
    comparison_summary_json: Dict[str, Any]
    feature_importance_json: List[Dict[str, Any]]
    artifact_path: str
    artifact_sha256: str
    promoted_at: Optional[datetime] = None
    created_at: datetime


class TrainDelayPredictionRequest(BaseModel):
    train_number: str = Field(default="12001", min_length=1, max_length=32)
    category: str = Field(default="Express")
    priority: str = Field(default="High")
    track_section: str = Field(default="SEC-NDLS-GZB-UP")
    departure_time: str = Field(default="08:00")
    arrival_time: str = Field(default="12:30")
    day_of_week: int = Field(default=2, ge=0, le=6)
    prior_hour_density: int = Field(default=3, ge=0, le=50)
    active_maintenance_overlap: int = Field(default=0, ge=0, le=1)
    scenario_code: Optional[str] = None
    delay_model_uid: Optional[str] = None
    risk_model_uid: Optional[str] = None


class ScenarioDelayPredictionRequest(BaseModel):
    scenario_code: str = Field(..., min_length=1, max_length=64)
    active_maintenance_overlap: int = Field(default=0, ge=0, le=1)


class TrafficDensityForecastRequest(BaseModel):
    track_section: str = Field(default="SEC-NDLS-GZB-UP")
    start_hour: int = Field(default=6, ge=0, le=23)
    horizon_hours: int = Field(default=8, ge=1, le=24)
    day_of_week: int = Field(default=2, ge=0, le=6)
    initial_lag_1: float = Field(default=3.0, ge=0.0, le=50.0)
    initial_lag_2: float = Field(default=2.0, ge=0.0, le=50.0)
    initial_lag_prev_day: float = Field(default=3.0, ge=0.0, le=50.0)
    model_uid: Optional[str] = None


class MaintenanceImpactPredictionRequest(BaseModel):
    track_section_id: str = Field(default="SEC-NDLS-GZB-UP")
    start_hour: int = Field(default=2, ge=0, le=23)
    duration_minutes: int = Field(default=180, ge=30, le=720)
    scheduled_trains_in_window: int = Field(default=2, ge=0, le=50)
    high_priority_trains_in_window: int = Field(default=1, ge=0, le=50)
    existing_blocks_overlap: int = Field(default=0, ge=0, le=10)
    historical_section_density: Optional[float] = Field(None, ge=0.0, le=50.0)
    model_uid: Optional[str] = None


class AnomalyObservationInput(BaseModel):
    label: str = Field(default="Observation")
    delay_minutes: float
    prior_hour_density: float = Field(default=2.0, ge=0.0)
    scheduled_duration_min: float = Field(default=120.0, ge=1.0)
    active_maintenance_overlap: int = Field(default=0, ge=0, le=1)


class AnomalyDetectRequest(BaseModel):
    observations: Optional[List[AnomalyObservationInput]] = None
    model_uid: Optional[str] = None


class MLPredictionRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prediction_uid: str
    model_uid: str
    task_type: str
    entity_reference: Optional[str] = None
    scenario_code: Optional[str] = None
    classification_badge: str
    safety_disclaimer: str
    predicted_value_json: Dict[str, Any]
    uncertainty_json: Dict[str, Any]
    warnings_json: List[str]
    actual_outcome_json: Optional[Dict[str, Any]] = None
    actual_error_json: Optional[Dict[str, Any]] = None
    created_at: datetime


class RecordActualOutcomeRequest(BaseModel):
    actual_value: Union[float, int, str]


class MLMonitoringResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    monitor_uid: str
    model_uid: str
    task_type: str
    prediction_count: int
    actual_outcome_count: int
    drift_status: str
    drift_metrics_json: Dict[str, Any]
    post_hoc_metrics_json: Dict[str, Any]
    alerts_json: List[str]
    created_at: datetime


class OptimizationCompareRequest(OptimizationRunRequest):
    """Executes side-by-side comparison of Baseline Phase 5 vs Phase 6 AI-Assisted optimization."""
