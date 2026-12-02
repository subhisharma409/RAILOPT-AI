"""Pydantic schemas for Track Sections and Corridor Topology."""

from typing import Optional, List
from pydantic import BaseModel, Field


class TrackSectionResponse(BaseModel):
    id: str = Field(..., description="Unique section identifier (e.g. SEC-NDLS-GZB-UP)")
    name: str = Field(..., description="Human-readable section name")
    code: str = Field(..., description="Short corridor segment code")
    origin: str = Field(..., description="Origin station code")
    destination: str = Field(..., description="Destination station code")
    direction: str = Field(..., description="UP, DN, or BOTH")
    length_km: float = Field(..., description="Length of track section in kilometers")
    speed_limit_kmph: int = Field(..., description="Maximum permissible line speed")
    has_ohe: bool = Field(default=True, description="25kV AC Overhead Electrification status")
    electrification_status: str = Field(default="25kV AC")
    loop_lines_available: List[str] = Field(default=[], description="List of connected loop lines/sidings")
    max_axle_load_tonnes: float = Field(default=22.82)
    is_blocked: bool = Field(default=False)

    class Config:
        from_attributes = True


class StationResponse(BaseModel):
    code: str
    name: str
    junction: bool = False
    division: Optional[str] = None

    class Config:
        from_attributes = True
