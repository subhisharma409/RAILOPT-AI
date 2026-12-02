"""Scheduling Evaluation model storing conflict detection results."""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class SchedulingEvaluation(Base):
    __tablename__ = "scheduling_evaluations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    evaluation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    maintenance_block_id: Mapped[int] = mapped_column(Integer, ForeignKey("maintenance_blocks.id", ondelete="CASCADE"), index=True, nullable=False)
    scenario_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("scenarios.id", ondelete="SET NULL"), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="FEASIBLE_CANDIDATE", nullable=False)
    feasibility_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    total_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    impacted_trains_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    impacted_trains_data: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    draft_collisions_data: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safety_disclaimer: Mapped[str] = mapped_column(
        String(255),
        default="SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION",
        nullable=False
    )

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    maintenance_block: Mapped["MaintenanceBlock"] = relationship("MaintenanceBlock", back_populates="evaluations")  # type: ignore
    candidate_windows: Mapped[List["CandidateWindow"]] = relationship("CandidateWindow", back_populates="evaluation", cascade="all, delete-orphan")  # type: ignore

    def __repr__(self) -> str:
        return f"<SchedulingEvaluation(id='{self.evaluation_id}', score={self.feasibility_score})>"
