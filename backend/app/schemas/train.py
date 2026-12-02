"""Pydantic schemas for Train services."""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
import re


def validate_time_str(v: str) -> str:
    if not isinstance(v, str) or not re.match(r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$", v.strip()):
        raise ValueError("Time must be in 24-hour HH:MM format (e.g. 06:30, 22:15)")
    return v.strip()


class TrainBase(BaseModel):
    train_number: str = Field(..., min_length=1, max_length=32, description="Unique train service identifier")
    train_name: str = Field(..., min_length=1, max_length=128)
    category: str = Field(default="Express", description="Express, Passenger, Freight, or Special")
    origin: str = Field(default="NDLS", max_length=32)
    destination: str = Field(default="CNB", max_length=32)
    priority: str = Field(default="Medium", description="High, Medium, or Low")
    departure_time: str = Field(..., description="Departure time in HH:MM format")
    arrival_time: str = Field(..., description="Arrival time in HH:MM format")
    track_section: str = Field(default="SEC-NDLS-GZB-UP", max_length=64)
    direction: str = Field(default="UP", description="UP or DN")
    status: str = Field(default="SCHEDULED", max_length=32)

    @field_validator("departure_time", "arrival_time")
    @classmethod
    def validate_times(cls, v: str) -> str:
        return validate_time_str(v)


class TrainCreate(TrainBase):
    train_id: Optional[str] = Field(None, description="Optional custom train id")


class TrainUpdate(BaseModel):
    train_name: Optional[str] = None
    category: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    priority: Optional[str] = None
    departure_time: Optional[str] = None
    arrival_time: Optional[str] = None
    track_section: Optional[str] = None
    direction: Optional[str] = None
    status: Optional[str] = None

    @field_validator("departure_time", "arrival_time")
    @classmethod
    def validate_optional_times(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return validate_time_str(v)
        return v


class TrainResponse(TrainBase):
    id: int
    train_id: str
    scenario_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TrainBulkImportRequest(BaseModel):
    replace_existing: bool = Field(default=False)
    trains: List[TrainCreate]


class TrainBulkImportResponse(BaseModel):
    imported_count: int
    total_trains: int
    warnings: List[str] = []
