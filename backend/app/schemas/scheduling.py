"""Pydantic schemas for Scheduling Evaluation and Candidate Comparison."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from backend.app.schemas.maintenance import MaintenanceBlockCreate


class EvaluationRequest(BaseModel):
    scenario_id: Optional[str] = Field(None, description="Scenario code to evaluate against; defaults to active baseline")
    block_draft: MaintenanceBlockCreate


class ImpactedTrainDetail(BaseModel):
    train_number: str
    train_name: str
    category: str
    priority: str
    departure_time: str
    arrival_time: str
    estimated_delay_minutes: int
    regulation_action: str
    conflict_severity: str  # HIGH, MEDIUM, LOW


class DraftCollisionDetail(BaseModel):
    block_code: str
    title: str
    start_time: str
    end_time: str


class CandidateWindowSchema(BaseModel):
    id: str = Field(..., description="CANDIDATE-A, CANDIDATE-B, CANDIDATE-C")
    name: str
    startTime: str
    endTime: str
    durationMinutes: int
    feasibilityScore: int
    totalDelayMinutes: int
    badge: str  # RECOMMENDED, FEASIBLE WITH REGULATION, HIGH CONFLICT
    rationale: str
    isBestChoice: bool = False


class EvaluationResponse(BaseModel):
    status: str  # FEASIBLE_CANDIDATE, CONFLICT_DETECTED, REQUIRES_REVIEW, VALIDATION_ERROR
    feasibility_score: int
    total_delay_minutes: int
    impacted_trains: List[ImpactedTrainDetail] = []
    draft_collisions: List[DraftCollisionDetail] = []
    summary: str
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class CandidateWindowsResponse(BaseModel):
    candidates: List[CandidateWindowSchema]
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"
