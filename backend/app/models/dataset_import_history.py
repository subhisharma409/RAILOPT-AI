"""DatasetImportHistory model recording provenance, ingestion jobs, approvals, rejections, and rollbacks."""

from datetime import datetime, timezone
from typing import Optional, Any, Dict
from sqlalchemy import String, Text, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class DatasetImportHistory(Base):
    __tablename__ = "dataset_import_history"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    action: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )  # UPLOAD, VALIDATE, APPROVE, REJECT, IMPORT, ROLLBACK
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # SUCCESS, FAILED, ROLLED_BACK
    import_strategy: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    target_scenario_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    imported_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skipped_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rejected_record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    actor_user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    details_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="import_history")  # type: ignore
    actor_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[actor_user_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<DatasetImportHistory(job='{self.job_uid}', action='{self.action}', status='{self.status}')>"
