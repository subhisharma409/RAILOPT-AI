"""Pydantic schemas for Timetable Scenarios."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from backend.app.schemas.train import TrainResponse, TrainCreate


class ScenarioBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: Optional[str] = Field(None, max_length=500)
    corridor_name: str = Field(default="Northern Corridor (NDLS - CNB)", max_length=128)


class ScenarioCreate(ScenarioBase):
    scenario_id: Optional[str] = Field(None, description="Optional custom scenario identifier (e.g. SCEN-04)")
    trains: Optional[List[TrainCreate]] = Field(default=[], description="Initial train services to associate")


class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    corridor_name: Optional[str] = None


class ScenarioSummary(ScenarioBase):
    id: int
    scenario_id: str
    is_default: bool
    is_custom: bool
    train_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScenarioDetail(ScenarioBase):
    id: int
    scenario_id: str
    is_default: bool
    is_custom: bool
    trains: List[TrainResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
