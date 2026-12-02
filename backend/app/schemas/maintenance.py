"""Pydantic schemas for Maintenance Blocks and Possessions."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
import re


def validate_time_str(v: str) -> str:
    if not isinstance(v, str) or not re.match(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$", v.strip()):
        raise ValueError("Time must be in 24-hour HH:MM format (e.g. 01:00, 04:30)")
    return v.strip()


class MaintenanceBlockBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=128)
    block_code: Optional[str] = Field(None, max_length=64)
    corridor_name: str = Field(default="Northern Corridor (NDLS - CNB)", max_length=128)
    track_section_id: str = Field(..., min_length=1, max_length=64)
    direction: str = Field(default="UP", description="UP, DN, or BOTH")
    maintenance_type: str = Field(default="Ballast Tamping", max_length=64)
    start_time: str = Field(..., description="Start time in HH:MM format")
    end_time: str = Field(..., description="End time in HH:MM format")
    requested_duration_minutes: int = Field(..., gt=0, description="Duration in minutes")
    priority: str = Field(default="High", description="High, Medium, or Low")
    preferred_alternative: Optional[str] = Field(None, max_length=64)
    description: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_times(cls, v: str) -> str:
        return validate_time_str(v)


class MaintenanceBlockCreate(MaintenanceBlockBase):
    pass


class MaintenanceBlockUpdate(BaseModel):
    title: Optional[str] = None
    corridor_name: Optional[str] = None
    track_section_id: Optional[str] = None
    direction: Optional[str] = None
    maintenance_type: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    requested_duration_minutes: Optional[int] = Field(None, gt=0)
    priority: Optional[str] = None
    preferred_alternative: Optional[str] = None
    description: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_optional_times(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return validate_time_str(v)
        return v


class MaintenanceBlockResponse(MaintenanceBlockBase):
    id: int
    block_code: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
