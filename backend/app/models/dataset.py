"""Dataset model tracking uploaded/ingested railway datasets, quality metrics, and workflow approval state."""

from datetime import datetime, timezone
from typing import Optional, Any, Dict, List
from sqlalchemy import String, Text, Integer, Float, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    dataset_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    data_source_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dataset_category: Mapped[str] = mapped_column(String(64), default="TRAIN_TIMETABLE", nullable=False, index=True)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)  # CSV, JSON
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="1.0", nullable=False)

    # Lifecycle & Validation States
    status: Mapped[str] = mapped_column(
        String(32), default="UPLOADED", index=True, nullable=False
    )  # UPLOADED, PROCESSING, VALIDATION_FAILED, AWAITING_REVIEW, APPROVED, REJECTED, IMPORTED, FAILED
    validation_status: Mapped[str] = mapped_column(
        String(32), default="PENDING", index=True, nullable=False
    )  # PENDING, PASSED, PASSED_WITH_WARNINGS, FAILED

    # Record Counts
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    invalid_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    warning_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Quality Metrics & Payloads
    quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    quality_breakdown_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    detected_columns_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    field_mappings_json: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)
    preview_rows_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    normalized_records_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)

    # Integration & Provenance
    import_strategy: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    target_scenario_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    uploaded_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    imported_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    data_source: Mapped[Optional["DataSource"]] = relationship("DataSource", back_populates="datasets")  # type: ignore
    uploaded_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[uploaded_by_id])  # type: ignore
    reviewed_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by_id])  # type: ignore
    validation_issues: Mapped[List["DatasetValidationIssue"]] = relationship(
        "DatasetValidationIssue", back_populates="dataset", cascade="all, delete-orphan"
    )  # type: ignore
    import_history: Mapped[List["DatasetImportHistory"]] = relationship(
        "DatasetImportHistory", back_populates="dataset", cascade="all, delete-orphan"
    )  # type: ignore

    def __repr__(self) -> str:
        return f"<Dataset(uid='{self.dataset_uid}', status='{self.status}', score={self.quality_score})>"
