"""Health and readiness schemas."""

from typing import Optional
from pydantic import BaseModel, Field


class DatabaseStatus(BaseModel):
    connected: bool = Field(..., description="Whether database connection succeeded")
    latency_ms: Optional[float] = Field(None, description="Query round-trip latency in milliseconds")
    dialect: Optional[str] = Field(None, description="SQL database dialect")
    error: Optional[str] = Field(None, description="Error detail if connection failed")


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "healthy"})
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")
    version: str = Field(..., json_schema_extra={"example": "0.1.0"})


class ReadinessResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "ready"})
    ready: bool = Field(..., description="True if all critical dependencies are operational")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")
    database: DatabaseStatus
