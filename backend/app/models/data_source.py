"""DataSource model tracking synthetic and authorized external data origins."""

from datetime import datetime, timezone
from typing import Optional, Any, Dict, List
from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    source_identifier: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # SYNTHETIC, CSV_UPLOAD, JSON_UPLOAD, EXTERNAL_IMPORT
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dataset_category: Mapped[str] = mapped_column(String(64), default="TRAIN_TIMETABLE", server_default="TRAIN_TIMETABLE", nullable=False)
    file_format: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)  # CSV, JSON, INTERNAL
    version: Mapped[str] = mapped_column(String(32), default="1.0", nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    ingestion_status: Mapped[str] = mapped_column(String(32), default="REGISTERED", server_default="REGISTERED", nullable=False)
    quality_status: Mapped[str] = mapped_column(String(32), default="VALIDATED", nullable=False)  # RAW, VALIDATING, VALIDATED, FAILED
    source_provenance: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    last_ingested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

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
    created_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_id])  # type: ignore
    datasets: Mapped[List["Dataset"]] = relationship("Dataset", back_populates="data_source")  # type: ignore

    def __repr__(self) -> str:
        return f"<DataSource(id='{self.source_identifier}', type='{self.source_type}')>"
