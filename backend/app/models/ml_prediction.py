"""MLPrediction database model storing forecasts, uncertainty bounds, explanations, and post-hoc outcomes."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class MLPrediction(Base):
    __tablename__ = "ml_predictions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    prediction_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    model_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ml_models.id", ondelete="CASCADE"), index=True, nullable=False
    )
    model_uid: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    task_type: Mapped[str] = mapped_column(String(48), index=True, nullable=False)
    entity_reference: Mapped[Optional[str]] = mapped_column(String(128), index=True, nullable=True)
    scenario_code: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)

    data_source_type: Mapped[str] = mapped_column(String(48), nullable=False)
    classification_badge: Mapped[str] = mapped_column(String(64), nullable=False)
    safety_disclaimer: Mapped[str] = mapped_column(
        String(255),
        default="SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION",
        nullable=False,
    )

    input_features_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    missing_features_json: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    predicted_value_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    uncertainty_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    explanation_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False)
    warnings_json: Mapped[List[str]] = mapped_column(JSON, nullable=False)

    actual_outcome_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    actual_error_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    outcome_recorded_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    outcome_recorded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    model: Mapped["MLModel"] = relationship("MLModel", foreign_keys=[model_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<MLPrediction(uid='{self.prediction_uid}', task='{self.task_type}', model='{self.model_uid}')>"
