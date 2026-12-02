"""DataSource management service for RailOpt AI Phase 4."""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from backend.app.models.data_source import DataSource
from backend.app.models.dataset import Dataset
from backend.app.schemas.ingestion import DataSourceCreate, DataSourceUpdate
from backend.app.services.auth_service import record_audit_log


DEFAULT_DATA_SOURCES = [
    {
        "source_identifier": "SYNTH-CORRIDOR-NR-01",
        "source_type": "SYNTHETIC",
        "name": "Northern Corridor Synthetic Timetable Baseline",
        "description": "Synthetic NDLS-GZB-CNB mixed passenger & express timetable used for simulated planning.",
        "dataset_category": "TRAIN_TIMETABLE",
        "file_format": "INTERNAL",
        "version": "1.0",
        "record_count": 24,
        "ingestion_status": "IMPORTED",
        "quality_status": "VALIDATED",
        "source_provenance": "RailOpt Synthetic Generator v1 (Non-Operational)",
    },
    {
        "source_identifier": "SYNTH-TOPO-NR-01",
        "source_type": "SYNTHETIC",
        "name": "NDLS-CNB Corridor Track Topology & Stations",
        "description": "Synthetic station junctions, loop lines, and electrification metadata for corridor planning.",
        "dataset_category": "TRACK_SECTIONS",
        "file_format": "INTERNAL",
        "version": "1.0",
        "record_count": 5,
        "ingestion_status": "IMPORTED",
        "quality_status": "VALIDATED",
        "source_provenance": "RailOpt Corridor Baseline Spec",
    },
]


class DataSourceService:
    @staticmethod
    def seed_defaults_if_empty(db: Session) -> None:
        count = db.execute(select(func.count(DataSource.id))).scalar() or 0
        if count == 0:
            now = datetime.now(timezone.utc)
            for item in DEFAULT_DATA_SOURCES:
                ds = DataSource(
                    source_identifier=item["source_identifier"],
                    source_type=item["source_type"],
                    name=item["name"],
                    description=item["description"],
                    dataset_category=item["dataset_category"],
                    file_format=item["file_format"],
                    version=item["version"],
                    record_count=item["record_count"],
                    ingestion_status=item["ingestion_status"],
                    quality_status=item["quality_status"],
                    source_provenance=item["source_provenance"],
                    last_ingested_at=now,
                    is_active=True,
                )
                db.add(ds)
            db.commit()

    @staticmethod
    def list_sources(
        db: Session,
        source_type: Optional[str] = None,
        category: Optional[str] = None,
        active_only: bool = False,
    ) -> List[DataSource]:
        DataSourceService.seed_defaults_if_empty(db)
        query = db.query(DataSource)
        if source_type:
            query = query.filter(DataSource.source_type == source_type.upper())
        if category:
            query = query.filter(DataSource.dataset_category == category.upper())
        if active_only:
            query = query.filter(DataSource.is_active.is_(True))
        return query.order_by(DataSource.id.asc()).all()

    @staticmethod
    def get_by_id_or_identifier(identifier: str, db: Session) -> Optional[DataSource]:
        DataSourceService.seed_defaults_if_empty(db)
        if identifier.isdigit():
            found = db.query(DataSource).filter(DataSource.id == int(identifier)).first()
            if found:
                return found
        return db.query(DataSource).filter(DataSource.source_identifier == identifier).first()

    @staticmethod
    def create_source(data: DataSourceCreate, user_id: Optional[int], db: Session) -> DataSource:
        DataSourceService.seed_defaults_if_empty(db)
        existing = db.query(DataSource).filter(DataSource.source_identifier == data.source_identifier).first()
        if existing:
            raise ValueError(f"DataSource identifier '{data.source_identifier}' already exists.")

        source = DataSource(
            source_identifier=data.source_identifier,
            source_type=data.source_type.upper(),
            name=data.name,
            description=data.description,
            dataset_category=data.dataset_category.upper(),
            file_format=(data.file_format or "CSV").upper(),
            version=data.version,
            record_count=0,
            ingestion_status="REGISTERED",
            quality_status="RAW",
            source_provenance=data.source_provenance or "User Registered Source",
            created_by_id=user_id,
            is_active=True,
            metadata_json=data.metadata_json,
        )
        db.add(source)
        db.flush()
        record_audit_log(
            db,
            action="DATA_SOURCE_CREATED",
            entity_type="DataSource",
            entity_id=source.source_identifier,
            user_id=user_id,
            details={"source_type": source.source_type, "name": source.name},
        )
        db.commit()
        db.refresh(source)
        return source

    @staticmethod
    def update_source(source: DataSource, data: DataSourceUpdate, user_id: Optional[int], db: Session) -> DataSource:
        updates = data.model_dump(exclude_unset=True)
        for field, val in updates.items():
            if val is not None:
                setattr(source, field, val)
        source.updated_at = datetime.now(timezone.utc)
        record_audit_log(
            db,
            action="DATA_SOURCE_UPDATED",
            entity_type="DataSource",
            entity_id=source.source_identifier,
            user_id=user_id,
            details={"updated_fields": list(updates.keys())},
        )
        db.commit()
        db.refresh(source)
        return source

    @staticmethod
    def delete_source(source: DataSource, user_id: Optional[int], db: Session) -> bool:
        linked_imported = (
            db.query(func.count(Dataset.id))
            .filter(Dataset.data_source_id == source.id, Dataset.status == "IMPORTED")
            .scalar()
            or 0
        )
        if linked_imported > 0:
            raise ValueError(
                f"Cannot delete DataSource '{source.source_identifier}' because {linked_imported} imported dataset(s) reference it for provenance."
            )
        ident = source.source_identifier
        db.delete(source)
        record_audit_log(
            db,
            action="DATA_SOURCE_DELETED",
            entity_type="DataSource",
            entity_id=ident,
            user_id=user_id,
            details={},
        )
        db.commit()
        return True


data_source_service = DataSourceService()
