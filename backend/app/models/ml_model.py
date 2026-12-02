"""MLModel database model for versioned model registry, metrics, provenance, and artifact verification."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class MLModel(Base):
    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    model_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    task_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    algorithm_name: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="EVALUATED", index=True, nullable=False)

    data_source_type: Mapped[str] = mapped_column(String(48), nullable=False)
    classification_badge: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_uid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    random_seed: Mapped[int] = mapped_column(Integer, default=42, nullable=False)

    feature_list_json: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    hyperparameters_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    training_metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    baseline_metrics_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    comparison_summary_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    feature_importance_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False)
    training_stats_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)

    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    promoted_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    promoted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    created_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_id])  # type: ignore
    promoted_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[promoted_by_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<MLModel(uid='{self.model_uid}', task='{self.task_type}', status='{self.status}')>"
