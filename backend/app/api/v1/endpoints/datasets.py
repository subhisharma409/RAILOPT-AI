"""Dataset Ingestion, Validation, Preview, Approval, and Import API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.ingestion import (
    DatasetSummaryResponse,
    DatasetDetailResponse,
    DatasetPreviewResponse,
    DatasetValidationReportResponse,
    DatasetApproveRequest,
    DatasetRejectRequest,
    DatasetImportRequest,
    DatasetImportResultResponse,
    DatasetHistoryEntryResponse,
    DataQualityMetricsResponse,
)
from backend.app.services.auth_service import require_roles
from backend.app.services.dataset_ingestion_service import (
    dataset_ingestion_service,
    IngestionWorkflowError,
)
from backend.app.services.ingestion_storage_service import FileValidationError

router = APIRouter()


def _to_detail_response(ds) -> DatasetDetailResponse:
    return DatasetDetailResponse(
        id=ds.id,
        dataset_uid=ds.dataset_uid,
        data_source_id=ds.data_source_id,
        name=ds.name,
        description=ds.description,
        dataset_category=ds.dataset_category,
        file_format=ds.file_format,
        original_filename=ds.original_filename,
        file_size_bytes=ds.file_size_bytes,
        content_sha256=ds.content_sha256,
        version=ds.version,
        status=ds.status,
        validation_status=ds.validation_status,
        record_count=ds.record_count,
        valid_record_count=ds.valid_record_count,
        invalid_record_count=ds.invalid_record_count,
        warning_record_count=ds.warning_record_count,
        duplicate_record_count=ds.duplicate_record_count,
        quality_score=ds.quality_score,
        target_scenario_id=ds.target_scenario_id,
        import_strategy=ds.import_strategy,
        uploaded_at=ds.uploaded_at,
        validated_at=ds.validated_at,
        reviewed_at=ds.reviewed_at,
        imported_at=ds.imported_at,
        quality_breakdown_json=ds.quality_breakdown_json,
        detected_columns_json=ds.detected_columns_json,
        field_mappings_json=ds.field_mappings_json,
        rejection_reason=ds.rejection_reason,
        error_summary=ds.error_summary,
        uploaded_by_username=ds.uploaded_by.username if ds.uploaded_by else None,
        reviewed_by_username=ds.reviewed_by.username if ds.reviewed_by else None,
    )


@router.get("", response_model=List[DatasetSummaryResponse])
def list_datasets(
    status_filter: Optional[str] = Query(None, alias="status"),
    dataset_category: Optional[str] = Query(None),
    data_source_id: Optional[int] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Lists uploaded and ingested datasets with pagination and filtering."""
    return dataset_ingestion_service.list_datasets(
        db,
        status=status_filter,
        dataset_category=dataset_category,
        data_source_id=data_source_id,
        limit=limit,
        offset=offset,
    )


@router.post("/upload", response_model=DatasetDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    dataset_category: str = Form("TRAIN_TIMETABLE"),
    version: str = Form("1.0"),
    data_source_identifier: Optional[str] = Form(None),
    target_scenario_id: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
):
    """Uploads a CSV or JSON railway dataset, runs parsing, normalization, validation, and scoring."""
    try:
        content_bytes = await file.read()
        ds = dataset_ingestion_service.upload_and_process(
            db=db,
            filename=file.filename or "",
            content_bytes=content_bytes,
            content_type=file.content_type,
            name=name,
            description=description,
            dataset_category=dataset_category,
            version=version,
            data_source_identifier=data_source_identifier,
            target_scenario_id=target_scenario_id,
            actor_user=current_user,
        )
        return _to_detail_response(ds)
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except IngestionWorkflowError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{dataset_id}", response_model=DatasetDetailResponse)
def get_dataset_detail(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves detailed metadata and quality summary for a dataset."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return _to_detail_response(ds)


@router.get("/{dataset_id}/status")
def get_dataset_status(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves current ingestion and validation status of a dataset."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return {
        "dataset_uid": ds.dataset_uid,
        "status": ds.status,
        "validation_status": ds.validation_status,
        "record_count": ds.record_count,
        "valid_record_count": ds.valid_record_count,
        "invalid_record_count": ds.invalid_record_count,
        "quality_score": ds.quality_score,
        "error_summary": ds.error_summary,
    }


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
def get_dataset_preview(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves detected columns, canonical field mappings, and normalized row previews."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return dataset_ingestion_service.get_preview(ds)


@router.post("/{dataset_id}/validate", response_model=DatasetValidationReportResponse)
def run_dataset_validation(
    dataset_id: str,
    target_scenario_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
):
    """Re-runs normalization, domain validation, and quality scoring on stored dataset."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    try:
        updated = dataset_ingestion_service.revalidate_dataset(
            db, ds, actor_user=current_user, target_scenario_id=target_scenario_id
        )
        return dataset_ingestion_service.get_validation_report(db, updated)
    except IngestionWorkflowError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{dataset_id}/validation", response_model=DatasetValidationReportResponse)
def get_dataset_validation_results(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves full validation report and granular issues for a dataset."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return dataset_ingestion_service.get_validation_report(db, ds)


@router.get("/{dataset_id}/quality", response_model=DataQualityMetricsResponse)
def get_dataset_quality_metrics(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves deterministic 5-dimension quality metrics for a dataset."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return dataset_ingestion_service.get_validation_report(db, ds).quality_metrics


@router.get("/{dataset_id}/history", response_model=List[DatasetHistoryEntryResponse])
def get_dataset_history(
    dataset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves dataset provenance and ingestion audit history."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return dataset_ingestion_service.get_history(db, ds)


@router.post("/{dataset_id}/approve", response_model=DatasetDetailResponse)
def approve_dataset(
    dataset_id: str,
    req: Optional[DatasetApproveRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("CONTROLLER", "ADMIN")),
):
    """Approves a validated dataset for workflow import (CONTROLLER or ADMIN required)."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    try:
        updated = dataset_ingestion_service.approve_dataset(
            db, ds, actor_user=current_user, notes=req.notes if req else None
        )
        return _to_detail_response(updated)
    except IngestionWorkflowError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/{dataset_id}/reject", response_model=DatasetDetailResponse)
def reject_dataset(
    dataset_id: str,
    req: DatasetRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("CONTROLLER", "ADMIN")),
):
    """Rejects a dataset with an explicit audit reason (CONTROLLER or ADMIN required)."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    try:
        updated = dataset_ingestion_service.reject_dataset(
            db, ds, actor_user=current_user, reason=req.reason
        )
        return _to_detail_response(updated)
    except IngestionWorkflowError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/{dataset_id}/import", response_model=DatasetImportResultResponse)
def import_approved_dataset(
    dataset_id: str,
    req: DatasetImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("CONTROLLER", "ADMIN")),
):
    """Atomically persists an APPROVED dataset into existing railway workflow entities (CONTROLLER or ADMIN required)."""
    ds = dataset_ingestion_service.get_dataset_by_uid_or_id(dataset_id, db)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    try:
        return dataset_ingestion_service.import_dataset(db, ds, req, actor_user=current_user)
    except IngestionWorkflowError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
