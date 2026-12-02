"""MLMonitoringRecord model persisting drift checks and post-hoc prediction error snapshots."""

from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlalchemy import String, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class MLMonitoringRecord(Base):
    __tablename__ = "ml_monitoring_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    monitor_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    model_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ml_models.id", ondelete="CASCADE"), index=True, nullable=False
    )
    model_uid: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    task_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)

    prediction_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    actual_outcome_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    drift_status: Mapped[str] = mapped_column(String(48), index=True, nullable=False)

    drift_metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    post_hoc_metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    alerts_json: Mapped[List[str]] = mapped_column(JSON, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    model: Mapped["MLModel"] = relationship("MLModel", foreign_keys=[model_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<MLMonitoringRecord(uid='{self.monitor_uid}', status='{self.drift_status}')>"
