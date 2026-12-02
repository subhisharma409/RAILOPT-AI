"""System metadata and environment schema."""

from typing import List
from pydantic import BaseModel, Field


class SystemInfoResponse(BaseModel):
    project_name: str = Field(..., json_schema_extra={"example": "RailOpt AI"})
    version: str = Field(..., json_schema_extra={"example": "0.1.0"})
    environment: str = Field(..., json_schema_extra={"example": "development"})
    api_prefix: str = Field(..., json_schema_extra={"example": "/api/v1"})
    docs_url: str = Field(..., json_schema_extra={"example": "/docs"})
    safety_disclaimer: str = Field(
        ...,
        description="Mandatory railway decision-support boundary notice",
    )
    supported_data_sources: List[str] = Field(
        default=["SYNTHETIC", "AUTHORIZED_API", "MANUAL_CSV"],
        description="Supported data ingestion sources",
    )
