"""Pydantic schemas for Phase 4 Railway Data Ingestion, Normalization, Validation & Quality."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class DataSourceCreate(BaseModel):
    source_identifier: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")
    source_type: str = Field(
        default="CSV_UPLOAD",
        description="SYNTHETIC, CSV_UPLOAD, JSON_UPLOAD, EXTERNAL_IMPORT",
    )
    name: str = Field(..., min_length=2, max_length=128)
    description: Optional[str] = Field(None, max_length=1000)
    dataset_category: str = Field(default="TRAIN_TIMETABLE", max_length=64)
    file_format: Optional[str] = Field(default="CSV", max_length=16)
    version: str = Field(default="1.0", max_length=32)
    source_provenance: Optional[str] = Field(None, max_length=255)
    metadata_json: Optional[Dict[str, Any]] = None


class DataSourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    description: Optional[str] = Field(None, max_length=1000)
    dataset_category: Optional[str] = Field(None, max_length=64)
    file_format: Optional[str] = Field(None, max_length=16)
    version: Optional[str] = Field(None, max_length=32)
    quality_status: Optional[str] = Field(None, max_length=32)
    ingestion_status: Optional[str] = Field(None, max_length=32)
    source_provenance: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None
    metadata_json: Optional[Dict[str, Any]] = None


class DataSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_identifier: str
    source_type: str
    name: str
    description: Optional[str] = None
    dataset_category: str
    file_format: Optional[str] = None
    version: str
    record_count: int
    ingestion_status: str
    quality_status: str
    source_provenance: Optional[str] = None
    created_by_id: Optional[int] = None
    is_active: bool
    metadata_json: Optional[Dict[str, Any]] = None
    last_ingested_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class ValidationIssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    rule_id: str
    category: str
    severity: str
    row_number: Optional[int] = None
    record_identifier: Optional[str] = None
    field_name: Optional[str] = None
    raw_value: Optional[str] = None
    message: str
    suggested_correction: Optional[str] = None


class DataQualityMetricsResponse(BaseModel):
    overall_score: float
    completeness_score: float
    validity_score: float
    uniqueness_score: float
    referential_integrity_score: float
    consistency_score: float
    total_records: int
    valid_records: int
    invalid_records: int
    warning_records: int
    duplicate_records: int
    error_count: int
    warning_count: int
    info_count: int
    missing_value_counts: Dict[str, int] = {}
    formula_description: str
    disclaimer: str = "HEURISTIC DATA QUALITY SCORE — NOT A CERTIFIED RAILWAY DATA RELIABILITY INDEX"


class DatasetSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_uid: str
    data_source_id: Optional[int] = None
    name: str
    description: Optional[str] = None
    dataset_category: str
    file_format: str
    original_filename: str
    file_size_bytes: int
    content_sha256: str
    version: str
    status: str
    validation_status: str
    record_count: int
    valid_record_count: int
    invalid_record_count: int
    warning_record_count: int
    duplicate_record_count: int
    quality_score: Optional[float] = None
    target_scenario_id: Optional[str] = None
    import_strategy: Optional[str] = None
    uploaded_at: datetime
    validated_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    imported_at: Optional[datetime] = None


class DatasetDetailResponse(DatasetSummaryResponse):
    quality_breakdown_json: Optional[Dict[str, Any]] = None
    detected_columns_json: Optional[List[str]] = None
    field_mappings_json: Optional[Dict[str, str]] = None
    rejection_reason: Optional[str] = None
    error_summary: Optional[str] = None
    uploaded_by_username: Optional[str] = None
    reviewed_by_username: Optional[str] = None
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class DatasetPreviewRow(BaseModel):
    row_number: int
    record_identifier: Optional[str] = None
    raw_data: Dict[str, Any]
    normalized_data: Dict[str, Any]
    status: str  # VALID, WARNING, ERROR
    issues: List[ValidationIssueResponse] = []


class DatasetPreviewResponse(BaseModel):
    dataset_uid: str
    dataset_category: str
    file_format: str
    detected_columns: List[str]
    field_mappings: Dict[str, str]
    total_records: int
    preview_limit: int
    rows: List[DatasetPreviewRow]
    can_approve: bool
    blocking_reason: Optional[str] = None


class DatasetValidationReportResponse(BaseModel):
    dataset_uid: str
    status: str
    validation_status: str
    can_approve: bool
    blocking_reason: Optional[str] = None
    quality_metrics: DataQualityMetricsResponse
    issues: List[ValidationIssueResponse]
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class DatasetRejectRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)


class DatasetApproveRequest(BaseModel):
    notes: Optional[str] = Field(None, max_length=500)


class DatasetImportRequest(BaseModel):
    import_strategy: str = Field(
        default="CREATE_NEW_SCENARIO",
        description="CREATE_NEW_SCENARIO, IMPORT_INTO_SCENARIO, MERGE_COMPATIBLE, REJECT_CONFLICTS",
    )
    target_scenario_id: Optional[str] = Field(None, description="Target scenario ID/code when importing into existing scenario")
    new_scenario_name: Optional[str] = Field(None, max_length=128)
    corridor_name: str = Field(default="Northern Corridor (NDLS - CNB)", max_length=128)


class DatasetImportResultResponse(BaseModel):
    dataset_uid: str
    job_uid: str
    status: str
    import_strategy: str
    target_scenario_id: Optional[str] = None
    imported_record_count: int
    skipped_record_count: int
    rejected_record_count: int
    message: str
    warnings: List[str] = []
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class DatasetHistoryEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_uid: str
    action: str
    status: str
    import_strategy: Optional[str] = None
    target_scenario_id: Optional[str] = None
    imported_record_count: int
    skipped_record_count: int
    rejected_record_count: int
    actor_username: Optional[str] = None
    details_json: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
