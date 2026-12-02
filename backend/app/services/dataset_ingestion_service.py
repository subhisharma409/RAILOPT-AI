"""Orchestration service for Phase 4 Railway Dataset Ingestion, Preview, Approval, and Persistence."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.models.dataset import Dataset
from backend.app.models.dataset_validation_issue import DatasetValidationIssue
from backend.app.models.dataset_import_history import DatasetImportHistory
from backend.app.models.data_source import DataSource
from backend.app.models.scenario import Scenario
from backend.app.models.train import Train
from backend.app.models.station import Station
from backend.app.models.track_section import TrackSection
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.user import User

from backend.app.services.ingestion_storage_service import (
    FileValidationError,
    detect_and_validate_file,
    save_uploaded_file_safely,
    read_stored_file_text,
)
from backend.app.services.parsing_service import ParsingError, parse_dataset_text
from backend.app.services.normalization_service import build_field_mapping, normalize_record
from backend.app.services.validation_service import validate_normalized_records
from backend.app.services.data_quality_service import evaluate_dataset_quality
from backend.app.services.track_section_service import track_section_service, STATIC_STATIONS
from backend.app.services.scenario_service import scenario_service
from backend.app.services.maintenance_service import maintenance_service
from backend.app.services.data_source_service import data_source_service
from backend.app.services.time_service import calculate_duration_minutes
from backend.app.services.auth_service import record_audit_log
from backend.app.schemas.ingestion import (
    DataQualityMetricsResponse,
    DatasetImportRequest,
    DatasetImportResultResponse,
    DatasetPreviewResponse,
    DatasetPreviewRow,
    DatasetValidationReportResponse,
    ValidationIssueResponse,
)

VALID_CATEGORIES = {"TRAIN_TIMETABLE", "STATIONS", "TRACK_SECTIONS", "MAINTENANCE_BLOCKS"}
VALID_IMPORT_STRATEGIES = {
    "CREATE_NEW_SCENARIO",
    "IMPORT_INTO_SCENARIO",
    "MERGE_COMPATIBLE",
    "REJECT_CONFLICTS",
}


class IngestionWorkflowError(ValueError):
    """Raised on workflow state transition or business rule violation."""


def _new_uid(prefix: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:6].upper()}"


def _resolve_target_train_numbers(db: Session, target_scenario_id: Optional[str]) -> set:
    if not target_scenario_id:
        return set()
    scen = scenario_service.get_scenario_by_id_or_code(target_scenario_id, db)
    if not scen:
        return set()
    return {t.train_number for t in db.query(Train.train_number).filter(Train.scenario_id == scen.id).all()}


def _run_pipeline_on_dataset(
    db: Session,
    dataset: Dataset,
    raw_text: str,
    actor_user_id: Optional[int],
    target_scenario_id: Optional[str] = None,
) -> None:
    """Executes parsing -> normalization -> validation -> quality evaluation on a Dataset."""
    dataset.status = "PROCESSING"
    db.flush()

    # Clear prior validation issues when re-validating
    db.query(DatasetValidationIssue).filter(DatasetValidationIssue.dataset_id == dataset.id).delete()
    db.flush()

    parsed = parse_dataset_text(raw_text, dataset.file_format, dataset_category=dataset.dataset_category)
    field_mapping = build_field_mapping(parsed.detected_columns, dataset.dataset_category)

    known_stations = track_section_service.get_known_station_codes(db)
    known_sections = track_section_service.get_known_section_codes(db)
    existing_target_trains = _resolve_target_train_numbers(db, target_scenario_id or dataset.target_scenario_id)

    normalized_records: List[Dict[str, Any]] = []
    raw_records: List[Dict[str, Any]] = []
    row_numbers: List[int] = []
    row_errors: List[List[str]] = []

    for rec in parsed.records:
        norm = normalize_record(
            rec.raw_data,
            field_mapping,
            dataset.dataset_category,
            known_station_codes=known_stations,
            known_section_codes=known_sections,
        )
        normalized_records.append(norm)
        raw_records.append(rec.raw_data)
        row_numbers.append(rec.row_number)
        row_errors.append(rec.structural_errors)

    val_res = validate_normalized_records(
        records=normalized_records,
        row_numbers=row_numbers,
        raw_records=raw_records,
        existing_row_errors=row_errors,
        dataset_category=dataset.dataset_category,
        known_station_codes=known_stations,
        known_section_codes=known_sections,
        existing_target_train_numbers=existing_target_trains,
        detected_columns=parsed.detected_columns,
        field_mappings=field_mapping,
    )

    quality = evaluate_dataset_quality(
        normalized_records=normalized_records,
        row_numbers=row_numbers,
        validation_result=val_res,
        dataset_category=dataset.dataset_category,
    )

    # Persist granular issues
    issues_by_row: Dict[int, List[Dict[str, Any]]] = {}
    for f in val_res.findings:
        issue_row = DatasetValidationIssue(
            dataset_id=dataset.id,
            rule_id=f.rule_id,
            category=f.category,
            severity=f.severity,
            row_number=f.row_number,
            record_identifier=f.record_identifier,
            field_name=f.field_name,
            raw_value=f.raw_value,
            message=f.message,
            suggested_correction=f.suggested_correction,
        )
        db.add(issue_row)
        if f.row_number is not None:
            issues_by_row.setdefault(f.row_number, []).append(
                {
                    "rule_id": f.rule_id,
                    "category": f.category,
                    "severity": f.severity,
                    "row_number": f.row_number,
                    "record_identifier": f.record_identifier,
                    "field_name": f.field_name,
                    "raw_value": f.raw_value,
                    "message": f.message,
                    "suggested_correction": f.suggested_correction,
                }
            )

    # Build preview rows (first 100 rows for lightweight preview rendering)
    preview_rows: List[Dict[str, Any]] = []
    for idx in range(min(100, len(normalized_records))):
        rn = row_numbers[idx]
        norm = normalized_records[idx]
        rec_id = (
            norm.get("train_number")
            or norm.get("code")
            or norm.get("section_code")
            or norm.get("block_code")
            or f"ROW-{rn}"
        )
        preview_rows.append(
            {
                "row_number": rn,
                "record_identifier": str(rec_id),
                "raw_data": raw_records[idx],
                "normalized_data": norm,
                "status": val_res.row_statuses.get(rn, "VALID"),
                "issues": issues_by_row.get(rn, []),
            }
        )

    now = datetime.now(timezone.utc)
    dataset.detected_columns_json = parsed.detected_columns
    dataset.field_mappings_json = field_mapping
    dataset.preview_rows_json = preview_rows
    dataset.normalized_records_json = normalized_records
    dataset.record_count = quality.total_records
    dataset.valid_record_count = quality.valid_records
    dataset.invalid_record_count = quality.invalid_records
    dataset.warning_record_count = quality.warning_records
    dataset.duplicate_record_count = quality.duplicate_records
    dataset.quality_score = quality.overall_score
    dataset.quality_breakdown_json = quality.model_dump()
    dataset.validated_at = now

    if quality.error_count > 0 or quality.invalid_records > 0:
        dataset.validation_status = "FAILED"
        dataset.status = "VALIDATION_FAILED"
        dataset.error_summary = (
            f"{quality.error_count} blocking validation error(s) across {quality.invalid_records} invalid record(s)."
        )
    elif quality.warning_count > 0:
        dataset.validation_status = "PASSED_WITH_WARNINGS"
        dataset.status = "AWAITING_REVIEW"
        dataset.error_summary = None
    else:
        dataset.validation_status = "PASSED"
        dataset.status = "AWAITING_REVIEW"
        dataset.error_summary = None

    hist = DatasetImportHistory(
        dataset_id=dataset.id,
        job_uid=_new_uid("JOB"),
        action="VALIDATE",
        status="SUCCESS" if dataset.validation_status != "FAILED" else "FAILED",
        target_scenario_id=target_scenario_id or dataset.target_scenario_id,
        imported_record_count=0,
        skipped_record_count=0,
        rejected_record_count=quality.invalid_records,
        actor_user_id=actor_user_id,
        details_json={
            "overall_score": quality.overall_score,
            "error_count": quality.error_count,
            "warning_count": quality.warning_count,
        },
        error_message=dataset.error_summary,
    )
    db.add(hist)


class DatasetIngestionService:
    @staticmethod
    def list_datasets(
        db: Session,
        status: Optional[str] = None,
        dataset_category: Optional[str] = None,
        data_source_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Dataset]:
        query = db.query(Dataset)
        if status:
            query = query.filter(Dataset.status == status.upper())
        if dataset_category:
            query = query.filter(Dataset.dataset_category == dataset_category.upper())
        if data_source_id is not None:
            query = query.filter(Dataset.data_source_id == data_source_id)
        return query.order_by(Dataset.created_at.desc(), Dataset.id.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_dataset_by_uid_or_id(identifier: str, db: Session) -> Optional[Dataset]:
        if identifier.isdigit():
            ds = db.query(Dataset).filter(Dataset.id == int(identifier)).first()
            if ds:
                return ds
        return db.query(Dataset).filter(Dataset.dataset_uid == identifier).first()

    @staticmethod
    def upload_and_process(
        db: Session,
        filename: str,
        content_bytes: bytes,
        content_type: Optional[str],
        name: Optional[str],
        description: Optional[str],
        dataset_category: str,
        version: str,
        data_source_identifier: Optional[str],
        target_scenario_id: Optional[str],
        actor_user: Optional[User],
    ) -> Dataset:
        cat = (dataset_category or "TRAIN_TIMETABLE").strip().upper()
        if cat not in VALID_CATEGORIES:
            raise FileValidationError(
                f"Invalid dataset_category '{cat}'. Supported: {', '.join(sorted(VALID_CATEGORIES))}."
            )

        safe_name, file_format, decoded_text, sha256 = detect_and_validate_file(
            raw_filename=filename,
            content_bytes=content_bytes,
            content_type=content_type,
        )

        # Duplicate fingerprint check: prevent blind duplicate upload of identical file & version
        dup = (
            db.query(Dataset)
            .filter(
                Dataset.content_sha256 == sha256,
                Dataset.version == version,
                Dataset.status.in_(["AWAITING_REVIEW", "APPROVED", "IMPORTED"]),
            )
            .first()
        )
        if dup:
            raise IngestionWorkflowError(
                f"Identical dataset content (SHA-256 {sha256[:12]}...) with version '{version}' already exists as '{dup.dataset_uid}' (status: {dup.status}). Increment version string to upload a revised edition."
            )

        # Resolve DataSource (ensuring baseline sources are seeded)
        source_obj: Optional[DataSource] = None
        if data_source_identifier:
            source_obj = data_source_service.get_by_id_or_identifier(data_source_identifier, db)
            if not source_obj:
                raise FileValidationError(f"DataSource '{data_source_identifier}' not found.")

        storage_disk_name = save_uploaded_file_safely(content_bytes, file_format)
        actor_id = actor_user.id if actor_user else None

        dataset = Dataset(
            dataset_uid=_new_uid("DS"),
            data_source_id=source_obj.id if source_obj else None,
            name=(name or safe_name).strip()[:128],
            description=description,
            dataset_category=cat,
            file_format=file_format,
            original_filename=safe_name,
            storage_path=storage_disk_name,
            file_size_bytes=len(content_bytes),
            content_sha256=sha256,
            version=version or "1.0",
            status="UPLOADED",
            validation_status="PENDING",
            target_scenario_id=target_scenario_id,
            uploaded_by_id=actor_id,
        )
        db.add(dataset)
        db.flush()

        upload_hist = DatasetImportHistory(
            dataset_id=dataset.id,
            job_uid=_new_uid("JOB"),
            action="UPLOAD",
            status="SUCCESS",
            target_scenario_id=target_scenario_id,
            actor_user_id=actor_id,
            details_json={"filename": safe_name, "bytes": len(content_bytes), "sha256": sha256},
        )
        db.add(upload_hist)

        try:
            _run_pipeline_on_dataset(db, dataset, decoded_text, actor_id, target_scenario_id=target_scenario_id)
        except ParsingError as p_err:
            dataset.status = "VALIDATION_FAILED"
            dataset.validation_status = "FAILED"
            dataset.error_summary = str(p_err)
            dataset.validated_at = datetime.now(timezone.utc)
            db.add(
                DatasetValidationIssue(
                    dataset_id=dataset.id,
                    rule_id="STRUCT-PARSE",
                    category="STRUCTURAL",
                    severity="ERROR",
                    row_number=1,
                    message=str(p_err),
                    suggested_correction="Verify CSV/JSON formatting and required structure.",
                )
            )
            db.add(
                DatasetImportHistory(
                    dataset_id=dataset.id,
                    job_uid=_new_uid("JOB"),
                    action="VALIDATE",
                    status="FAILED",
                    actor_user_id=actor_id,
                    error_message=str(p_err),
                )
            )

        record_audit_log(
            db,
            action="DATASET_UPLOADED",
            entity_type="Dataset",
            entity_id=dataset.dataset_uid,
            user_id=actor_id,
            details={
                "filename": safe_name,
                "category": cat,
                "status": dataset.status,
                "quality_score": dataset.quality_score,
            },
        )
        db.commit()
        db.refresh(dataset)
        return dataset

    @staticmethod
    def revalidate_dataset(
        db: Session,
        dataset: Dataset,
        actor_user: Optional[User],
        target_scenario_id: Optional[str] = None,
    ) -> Dataset:
        if dataset.status == "IMPORTED":
            raise IngestionWorkflowError("Cannot revalidate a dataset that has already been imported.")

        raw_text = read_stored_file_text(dataset.storage_path)
        actor_id = actor_user.id if actor_user else None
        _run_pipeline_on_dataset(
            db, dataset, raw_text, actor_id, target_scenario_id=target_scenario_id or dataset.target_scenario_id
        )
        record_audit_log(
            db,
            action="DATASET_VALIDATED",
            entity_type="Dataset",
            entity_id=dataset.dataset_uid,
            user_id=actor_id,
            details={"status": dataset.status, "quality_score": dataset.quality_score},
        )
        db.commit()
        db.refresh(dataset)
        return dataset

    @staticmethod
    def get_preview(dataset: Dataset) -> DatasetPreviewResponse:
        rows_raw = dataset.preview_rows_json or []
        rows = [
            DatasetPreviewRow(
                row_number=r["row_number"],
                record_identifier=r.get("record_identifier"),
                raw_data=r.get("raw_data", {}),
                normalized_data=r.get("normalized_data", {}),
                status=r.get("status", "VALID"),
                issues=[ValidationIssueResponse(**iss) for iss in r.get("issues", [])],
            )
            for r in rows_raw
        ]
        can_approve, blocking_reason = DatasetIngestionService._check_approvable(dataset)
        return DatasetPreviewResponse(
            dataset_uid=dataset.dataset_uid,
            dataset_category=dataset.dataset_category,
            file_format=dataset.file_format,
            detected_columns=dataset.detected_columns_json or [],
            field_mappings=dataset.field_mappings_json or {},
            total_records=dataset.record_count,
            preview_limit=100,
            rows=rows,
            can_approve=can_approve,
            blocking_reason=blocking_reason,
        )

    @staticmethod
    def _check_approvable(dataset: Dataset) -> Tuple[bool, Optional[str]]:
        if dataset.status == "IMPORTED":
            return False, "Dataset has already been imported."
        if dataset.status == "REJECTED":
            return False, "Dataset has been rejected and cannot be approved."
        if dataset.record_count == 0:
            return False, "Dataset contains zero parsed records."
        if dataset.invalid_record_count > 0 or dataset.validation_status == "FAILED":
            return (
                False,
                dataset.error_summary
                or f"Blocking validation errors exist ({dataset.invalid_record_count} invalid record(s)). Resolve errors before approval.",
            )
        return True, None

    @staticmethod
    def get_validation_report(db: Session, dataset: Dataset) -> DatasetValidationReportResponse:
        issues = (
            db.query(DatasetValidationIssue)
            .filter(DatasetValidationIssue.dataset_id == dataset.id)
            .order_by(DatasetValidationIssue.id.asc())
            .all()
        )
        q_dict = dataset.quality_breakdown_json or {
            "overall_score": dataset.quality_score or 0.0,
            "completeness_score": 0.0,
            "validity_score": 0.0,
            "uniqueness_score": 0.0,
            "referential_integrity_score": 0.0,
            "consistency_score": 0.0,
            "total_records": dataset.record_count,
            "valid_records": dataset.valid_record_count,
            "invalid_records": dataset.invalid_record_count,
            "warning_records": dataset.warning_record_count,
            "duplicate_records": dataset.duplicate_record_count,
            "error_count": sum(1 for i in issues if i.severity == "ERROR"),
            "warning_count": sum(1 for i in issues if i.severity == "WARNING"),
            "info_count": sum(1 for i in issues if i.severity == "INFO"),
            "missing_value_counts": {},
            "formula_description": "Heuristic quality breakdown",
        }
        can_approve, blocking_reason = DatasetIngestionService._check_approvable(dataset)
        return DatasetValidationReportResponse(
            dataset_uid=dataset.dataset_uid,
            status=dataset.status,
            validation_status=dataset.validation_status,
            can_approve=can_approve,
            blocking_reason=blocking_reason,
            quality_metrics=DataQualityMetricsResponse(**q_dict),
            issues=[ValidationIssueResponse.model_validate(i) for i in issues],
        )

    @staticmethod
    def approve_dataset(
        db: Session,
        dataset: Dataset,
        actor_user: User,
        notes: Optional[str] = None,
    ) -> Dataset:
        can_approve, blocking_reason = DatasetIngestionService._check_approvable(dataset)
        if not can_approve:
            raise IngestionWorkflowError(blocking_reason or "Dataset cannot be approved in its current state.")

        dataset.status = "APPROVED"
        dataset.reviewed_by_id = actor_user.id
        dataset.reviewed_at = datetime.now(timezone.utc)
        db.add(
            DatasetImportHistory(
                dataset_id=dataset.id,
                job_uid=_new_uid("JOB"),
                action="APPROVE",
                status="SUCCESS",
                actor_user_id=actor_user.id,
                details_json={"notes": notes or "Approved for railway workflow import"},
            )
        )
        record_audit_log(
            db,
            action="DATASET_APPROVED",
            entity_type="Dataset",
            entity_id=dataset.dataset_uid,
            user_id=actor_user.id,
            details={"notes": notes},
        )
        db.commit()
        db.refresh(dataset)
        return dataset

    @staticmethod
    def reject_dataset(
        db: Session,
        dataset: Dataset,
        actor_user: User,
        reason: str,
    ) -> Dataset:
        if dataset.status == "IMPORTED":
            raise IngestionWorkflowError("Cannot reject a dataset that has already been imported.")

        dataset.status = "REJECTED"
        dataset.rejection_reason = reason
        dataset.reviewed_by_id = actor_user.id
        dataset.reviewed_at = datetime.now(timezone.utc)
        db.add(
            DatasetImportHistory(
                dataset_id=dataset.id,
                job_uid=_new_uid("JOB"),
                action="REJECT",
                status="SUCCESS",
                actor_user_id=actor_user.id,
                details_json={"reason": reason},
            )
        )
        record_audit_log(
            db,
            action="DATASET_REJECTED",
            entity_type="Dataset",
            entity_id=dataset.dataset_uid,
            user_id=actor_user.id,
            details={"reason": reason},
        )
        db.commit()
        db.refresh(dataset)
        return dataset

    @staticmethod
    def import_dataset(
        db: Session,
        dataset: Dataset,
        req: DatasetImportRequest,
        actor_user: User,
    ) -> DatasetImportResultResponse:
        if dataset.status != "APPROVED":
            raise IngestionWorkflowError(
                f"Dataset must be APPROVED before importing into railway workflows (current status: {dataset.status})."
            )

        strategy = req.import_strategy.upper()
        if strategy not in VALID_IMPORT_STRATEGIES:
            raise IngestionWorkflowError(
                f"Invalid import_strategy '{strategy}'. Allowed: {', '.join(sorted(VALID_IMPORT_STRATEGIES))}."
            )

        records = dataset.normalized_records_json or []
        if not records:
            raise IngestionWorkflowError("Dataset has no normalized records to import.")

        job_uid = _new_uid("IMP")
        warnings: List[str] = []
        imported_count = 0
        skipped_count = 0
        rejected_count = 0
        resolved_target_scen_id = req.target_scenario_id

        # Ensure baseline entities are seeded before entering nested savepoint (avoid db.commit inside savepoint)
        if dataset.dataset_category == "TRAIN_TIMETABLE":
            scenario_service.seed_defaults_if_empty(db)
        elif dataset.dataset_category == "MAINTENANCE_BLOCKS":
            maintenance_service.seed_defaults_if_empty(db)

        # Execute domain persistence inside a nested transaction savepoint for guaranteed atomicity
        try:
            with db.begin_nested():
                if dataset.dataset_category == "TRAIN_TIMETABLE":
                    scen: Optional[Scenario] = None
                    if strategy == "CREATE_NEW_SCENARIO":
                        scen_code = f"SCEN-ING-{uuid.uuid4().hex[:6].upper()}"
                        scen = Scenario(
                            scenario_id=scen_code,
                            name=req.new_scenario_name or f"{dataset.name} ({dataset.version})",
                            description=f"Imported from dataset {dataset.dataset_uid} ({dataset.original_filename})",
                            corridor_name=req.corridor_name,
                            is_default=False,
                            is_custom=True,
                        )
                        db.add(scen)
                        db.flush()
                        resolved_target_scen_id = scen.scenario_id
                    else:
                        if not req.target_scenario_id:
                            raise IngestionWorkflowError(
                                f"target_scenario_id is required when import_strategy is '{strategy}'."
                            )
                        scen = scenario_service.get_scenario_by_id_or_code(req.target_scenario_id, db)
                        if not scen:
                            raise IngestionWorkflowError(f"Target scenario '{req.target_scenario_id}' not found.")
                        resolved_target_scen_id = scen.scenario_id

                    existing_trains = {
                        t.train_number: t for t in db.query(Train).filter(Train.scenario_id == scen.id).all()
                    }
                    ts = int(datetime.now(timezone.utc).timestamp())

                    for idx, rec in enumerate(records):
                        tnum = rec["train_number"]
                        if tnum in existing_trains:
                            if strategy == "REJECT_CONFLICTS":
                                raise IngestionWorkflowError(
                                    f"Conflict rejected: Train '{tnum}' already exists in scenario '{scen.scenario_id}'."
                                )
                            if strategy == "MERGE_COMPATIBLE":
                                # Update existing non-conflicting compatible train safely
                                tr = existing_trains[tnum]
                                tr.train_name = rec["train_name"]
                                tr.category = rec["category"]
                                tr.origin = rec["origin"]
                                tr.destination = rec["destination"]
                                tr.priority = rec["priority"]
                                tr.departure_time = rec["departure_time"]
                                tr.arrival_time = rec["arrival_time"]
                                tr.track_section = rec["track_section"]
                                tr.direction = rec["direction"]
                                tr.updated_at = datetime.now(timezone.utc)
                                imported_count += 1
                                warnings.append(f"Merged/updated existing train '{tnum}'.")
                                continue
                            # IMPORT_INTO_SCENARIO skips existing train numbers rather than overwriting silently
                            skipped_count += 1
                            warnings.append(f"Skipped existing train '{tnum}' in scenario '{scen.scenario_id}'.")
                            continue

                        tr = Train(
                            train_id=f"train-{tnum}-{ts}-{idx}",
                            scenario_id=scen.id,
                            train_number=tnum,
                            train_name=rec["train_name"],
                            category=rec["category"],
                            origin=rec["origin"],
                            destination=rec["destination"],
                            priority=rec["priority"],
                            departure_time=rec["departure_time"],
                            arrival_time=rec["arrival_time"],
                            track_section=rec["track_section"],
                            direction=rec["direction"],
                            status=rec.get("status", "SCHEDULED"),
                        )
                        db.add(tr)
                        existing_trains[tnum] = tr
                        imported_count += 1

                elif dataset.dataset_category == "STATIONS":
                    existing_codes = {s.code: s for s in db.query(Station).all()}
                    for rec in records:
                        code = rec["code"]
                        if code in existing_codes:
                            if strategy == "REJECT_CONFLICTS":
                                raise IngestionWorkflowError(f"Conflict rejected: Station '{code}' already exists.")
                            skipped_count += 1
                            warnings.append(f"Skipped existing station '{code}'.")
                            continue
                        st = Station(
                            code=code,
                            name=rec["name"],
                            zone=rec.get("zone") or "NR",
                            division=rec.get("division") or "Delhi (DLI)",
                            number_of_platforms=int(rec.get("number_of_platforms") or 2),
                            latitude=rec.get("latitude"),
                            longitude=rec.get("longitude"),
                            is_active=True,
                        )
                        db.add(st)
                        existing_codes[code] = st
                        imported_count += 1

                elif dataset.dataset_category == "TRACK_SECTIONS":
                    # Ensure baseline stations exist in DB for FK integrity
                    existing_stations = {s.code: s for s in db.query(Station).all()}
                    for base_st in STATIC_STATIONS:
                        if base_st["code"] not in existing_stations:
                            new_st = Station(
                                code=base_st["code"],
                                name=base_st["name"],
                                zone="NR",
                                division=base_st["division"],
                                number_of_platforms=4 if base_st["junction"] else 2,
                                is_active=True,
                            )
                            db.add(new_st)
                            db.flush()
                            existing_stations[new_st.code] = new_st

                    existing_secs = {s.section_code: s for s in db.query(TrackSection).all()}
                    for rec in records:
                        scode = rec["section_code"]
                        if scode in existing_secs:
                            if strategy == "REJECT_CONFLICTS":
                                raise IngestionWorkflowError(f"Conflict rejected: TrackSection '{scode}' already exists.")
                            skipped_count += 1
                            warnings.append(f"Skipped existing track section '{scode}'.")
                            continue

                        st_a = existing_stations.get(rec["start_station_code"])
                        st_b = existing_stations.get(rec["end_station_code"])
                        if not st_a or not st_b:
                            raise IngestionWorkflowError(
                                f"Cannot import TrackSection '{scode}': missing registered Station for '{rec['start_station_code']}' or '{rec['end_station_code']}'."
                            )
                        sec = TrackSection(
                            section_code=scode,
                            name=rec["name"],
                            start_station_id=st_a.id,
                            end_station_id=st_b.id,
                            length_km=float(rec["length_km"]),
                            line_type=rec.get("line_type") or "MAIN",
                            electrification_type=rec.get("electrification_type") or "25kV AC",
                            max_permissible_speed_kmh=int(rec.get("max_permissible_speed_kmh") or 110),
                            is_blocked=False,
                        )
                        db.add(sec)
                        existing_secs[scode] = sec
                        imported_count += 1

                elif dataset.dataset_category == "MAINTENANCE_BLOCKS":
                    existing_blocks = {b.block_code: b for b in db.query(MaintenanceBlock).all()}
                    for rec in records:
                        bcode = rec["block_code"]
                        if bcode in existing_blocks:
                            if strategy == "REJECT_CONFLICTS":
                                raise IngestionWorkflowError(f"Conflict rejected: MaintenanceBlock '{bcode}' already exists.")
                            if strategy == "MERGE_COMPATIBLE":
                                blk = existing_blocks[bcode]
                                blk.title = rec["title"]
                                blk.track_section_id = rec["track_section_id"]
                                blk.direction = rec["direction"]
                                blk.maintenance_type = rec["maintenance_type"]
                                blk.start_time = rec["start_time"]
                                blk.end_time = rec["end_time"]
                                blk.requested_duration_minutes = rec.get("requested_duration_minutes") or calculate_duration_minutes(
                                    rec["start_time"], rec["end_time"]
                                )
                                blk.priority = rec.get("priority") or "Medium"
                                imported_count += 1
                                continue
                            skipped_count += 1
                            warnings.append(f"Skipped existing block '{bcode}'.")
                            continue

                        dur = rec.get("requested_duration_minutes") or calculate_duration_minutes(
                            rec["start_time"], rec["end_time"]
                        )
                        blk = MaintenanceBlock(
                            block_code=bcode,
                            title=rec["title"],
                            corridor_name=rec.get("corridor_name") or req.corridor_name,
                            track_section_id=rec["track_section_id"],
                            direction=rec.get("direction") or "UP",
                            maintenance_type=rec.get("maintenance_type") or "Ballast Tamping",
                            start_time=rec["start_time"],
                            end_time=rec["end_time"],
                            requested_duration_minutes=int(dur),
                            priority=rec.get("priority") or "Medium",
                            preferred_alternative=rec.get("preferred_alternative"),
                            description=rec.get("description"),
                            notes=rec.get("notes"),
                            status="DRAFT",
                        )
                        db.add(blk)
                        existing_blocks[bcode] = blk
                        imported_count += 1

            # Savepoint succeeded — mark Dataset IMPORTED and update DataSource provenance
            now = datetime.now(timezone.utc)
            dataset.status = "IMPORTED"
            dataset.import_strategy = strategy
            dataset.target_scenario_id = resolved_target_scen_id
            dataset.imported_at = now

            if dataset.data_source_id:
                src = db.query(DataSource).filter(DataSource.id == dataset.data_source_id).first()
                if src:
                    src.record_count = (src.record_count or 0) + imported_count
                    src.ingestion_status = "IMPORTED"
                    src.quality_status = "VALIDATED"
                    src.last_ingested_at = now

            db.add(
                DatasetImportHistory(
                    dataset_id=dataset.id,
                    job_uid=job_uid,
                    action="IMPORT",
                    status="SUCCESS",
                    import_strategy=strategy,
                    target_scenario_id=resolved_target_scen_id,
                    imported_record_count=imported_count,
                    skipped_record_count=skipped_count,
                    rejected_record_count=rejected_count,
                    actor_user_id=actor_user.id,
                    details_json={"warnings": warnings},
                )
            )
            record_audit_log(
                db,
                action="DATASET_IMPORTED",
                entity_type="Dataset",
                entity_id=dataset.dataset_uid,
                user_id=actor_user.id,
                details={
                    "strategy": strategy,
                    "target_scenario_id": resolved_target_scen_id,
                    "imported": imported_count,
                    "skipped": skipped_count,
                },
            )
            db.commit()
            db.refresh(dataset)

        except Exception as exc:
            # Savepoint already rolled back any partial entity inserts; persist FAILED history safely
            db.add(
                DatasetImportHistory(
                    dataset_id=dataset.id,
                    job_uid=job_uid,
                    action="ROLLBACK",
                    status="ROLLED_BACK",
                    import_strategy=strategy,
                    target_scenario_id=resolved_target_scen_id,
                    imported_record_count=0,
                    skipped_record_count=0,
                    rejected_record_count=len(records),
                    actor_user_id=actor_user.id,
                    error_message=str(exc),
                )
            )
            db.commit()
            if isinstance(exc, IngestionWorkflowError):
                raise
            raise IngestionWorkflowError(f"Transactional import failed and rolled back cleanly: {exc}") from exc

        return DatasetImportResultResponse(
            dataset_uid=dataset.dataset_uid,
            job_uid=job_uid,
            status=dataset.status,
            import_strategy=strategy,
            target_scenario_id=resolved_target_scen_id,
            imported_record_count=imported_count,
            skipped_record_count=skipped_count,
            rejected_record_count=rejected_count,
            message=f"Successfully imported {imported_count} record(s) ({skipped_count} skipped) using {strategy}.",
            warnings=warnings,
        )

    @staticmethod
    def get_history(db: Session, dataset: Dataset) -> List[Dict[str, Any]]:
        rows = (
            db.query(DatasetImportHistory)
            .filter(DatasetImportHistory.dataset_id == dataset.id)
            .order_by(DatasetImportHistory.created_at.desc(), DatasetImportHistory.id.desc())
            .all()
        )
        res = []
        for r in rows:
            res.append(
                {
                    "id": r.id,
                    "job_uid": r.job_uid,
                    "action": r.action,
                    "status": r.status,
                    "import_strategy": r.import_strategy,
                    "target_scenario_id": r.target_scenario_id,
                    "imported_record_count": r.imported_record_count,
                    "skipped_record_count": r.skipped_record_count,
                    "rejected_record_count": r.rejected_record_count,
                    "actor_username": r.actor_user.username if r.actor_user else None,
                    "details_json": r.details_json,
                    "error_message": r.error_message,
                    "created_at": r.created_at,
                }
            )
        return res


dataset_ingestion_service = DatasetIngestionService()
