"""Pydantic schemas for Phase 5 Constraint-Based Optimization Engine & APIs."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator
import re
from backend.app.modules.optimization.objective_config import ObjectiveWeightsConfig, SolverExecutionLimits


def _validate_hhmm(v: str) -> str:
    if not isinstance(v, str) or not re.match(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$", v.strip()):
        raise ValueError("Time must be in 24-hour HH:MM format (e.g. 01:00, 22:30).")
    return v.strip()


class OptimizationTaskInput(BaseModel):
    task_code: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=128)
    track_section_id: str = Field(..., min_length=1, max_length=64)
    requested_start_time: str = Field(default="01:00")
    duration_minutes: int = Field(default=180, ge=15, le=720)
    priority: str = Field(default="High", description="High, Medium, or Low")

    @field_validator("requested_start_time")
    @classmethod
    def check_start(cls, v: str) -> str:
        return _validate_hhmm(v)


class OptimizationRunRequest(BaseModel):
    scenario_id: str = Field(..., min_length=1, max_length=64)
    dataset_uid: Optional[str] = Field(None, description="Optional validated dataset provenance reference")
    solver_type: str = Field(
        default="OR_TOOLS_CP_SAT",
        description="OR_TOOLS_CP_SAT or DETERMINISTIC_HEURISTIC",
    )
    tasks: List[OptimizationTaskInput] = Field(..., min_length=1, max_length=10)
    horizon_start_time: str = Field(default="00:00")
    horizon_end_time: str = Field(default="23:59")
    avoid_high_priority_trains: bool = Field(default=False)
    max_allowed_affected_trains: Optional[int] = Field(None, ge=0, le=100)
    allow_unscheduled: bool = Field(default=False)
    use_ai_predictions: bool = Field(default=False, description="Optional Phase 6 ML advisory soft-objective integration")
    ai_delay_weight: float = Field(default=0.5, ge=0.0, le=3.0)
    ai_risk_weight: float = Field(default=0.5, ge=0.0, le=3.0)
    weights: Optional[ObjectiveWeightsConfig] = None
    limits: Optional[SolverExecutionLimits] = None

    @field_validator("horizon_start_time", "horizon_end_time")
    @classmethod
    def check_horizon(cls, v: str) -> str:
        return _validate_hhmm(v)


class OptimizationConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    config_code: str
    name: str
    w1_train_delay: float
    w2_affected_trains: float
    w3_maintenance_conflict: float
    w4_requested_time_deviation: float
    w5_priority_penalty: float
    w6_schedule_change: float
    time_limit_seconds: float
    granularity_minutes: int
    max_candidates_per_task: int
    max_tasks_per_request: int
    updated_at: datetime


class OptimizationConfigUpdateRequest(BaseModel):
    w1_train_delay: Optional[float] = Field(None, ge=0.0, le=10.0)
    w2_affected_trains: Optional[float] = Field(None, ge=0.0, le=10.0)
    w3_maintenance_conflict: Optional[float] = Field(None, ge=0.0, le=10.0)
    w4_requested_time_deviation: Optional[float] = Field(None, ge=0.0, le=10.0)
    w5_priority_penalty: Optional[float] = Field(None, ge=0.0, le=10.0)
    w6_schedule_change: Optional[float] = Field(None, ge=0.0, le=10.0)
    time_limit_seconds: Optional[float] = Field(None, ge=0.5, le=30.0)
    granularity_minutes: Optional[int] = Field(None, ge=15, le=120)
    max_candidates_per_task: Optional[int] = Field(None, ge=3, le=48)
    max_tasks_per_request: Optional[int] = Field(None, ge=1, le=20)


class OptimizationCandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_uid: str
    task_code: str
    task_title: str
    track_section_id: str
    start_time: str
    end_time: str
    duration_minutes: int
    deviation_minutes: int
    is_baseline: bool
    is_selected: bool
    is_feasible: bool
    rank_order: int
    solver_status: str
    objective_score: float
    objective_breakdown_json: Dict[str, Any]
    affected_trains_count: int
    affected_high_priority_count: int
    estimated_delay_minutes: int
    max_individual_delay_minutes: int
    impacted_trains_json: Optional[List[Dict[str, Any]]] = None
    hard_constraint_violations_json: Optional[List[str]] = None
    selection_rationale: Optional[str] = None
    rejection_reason: Optional[str] = None


class OptimizationRunSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_uid: str
    scenario_code: str
    scenario_name: str
    dataset_uid: Optional[str] = None
    solver_name: str
    solver_version: str
    solver_status: str
    execution_time_ms: float
    num_decision_variables: int
    num_constraints: int
    objective_value: Optional[float] = None
    selected_candidate_uid: Optional[str] = None
    review_status: str
    created_at: datetime


class OptimizationRunDetailResponse(OptimizationRunSummaryResponse):
    request_params_json: Dict[str, Any]
    weights_json: Dict[str, Any]
    baseline_summary_json: Optional[Dict[str, Any]] = None
    comparison_json: Optional[Dict[str, Any]] = None
    hard_constraints_json: Optional[List[Dict[str, Any]]] = None
    soft_constraints_json: Optional[List[Dict[str, Any]]] = None
    explanations_json: Optional[List[str]] = None
    warnings_json: Optional[List[str]] = None
    unscheduled_tasks_json: Optional[List[str]] = None
    ai_integration_json: Optional[Dict[str, Any]] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    reviewed_by_username: Optional[str] = None
    created_by_username: Optional[str] = None
    candidates: List[OptimizationCandidateResponse] = []
    safety_disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class OptimizationReviewRequest(BaseModel):
    selected_candidate_uid: str = Field(..., min_length=1, max_length=64)
    review_status: str = Field(default="SELECTED_FOR_REVIEW", description="SELECTED_FOR_REVIEW or DISMISSED")
    review_notes: Optional[str] = Field(None, max_length=1000)
