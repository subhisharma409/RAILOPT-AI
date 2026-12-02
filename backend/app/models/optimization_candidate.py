"""OptimizationCandidate model storing evaluated candidate maintenance slots per OptimizationRun."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import String, Integer, Float, Boolean, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class OptimizationCandidate(Base):
    __tablename__ = "optimization_candidates"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("optimization_runs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    candidate_uid: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    task_code: Mapped[str] = mapped_column(String(64), nullable=False)
    task_title: Mapped[str] = mapped_column(String(128), nullable=False)
    track_section_id: Mapped[str] = mapped_column(String(64), nullable=False)
    start_time: Mapped[str] = mapped_column(String(16), nullable=False)
    end_time: Mapped[str] = mapped_column(String(16), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    deviation_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    is_baseline: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_feasible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    rank_order: Mapped[int] = mapped_column(Integer, default=999, nullable=False)
    solver_status: Mapped[str] = mapped_column(String(32), default="EVALUATED", nullable=False)

    objective_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    objective_breakdown_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    affected_trains_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    affected_high_priority_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_individual_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    impacted_trains_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    hard_constraint_violations_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    selection_rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    run: Mapped["OptimizationRun"] = relationship("OptimizationRun", back_populates="candidates")  # type: ignore

    def __repr__(self) -> str:
        return f"<OptimizationCandidate(uid='{self.candidate_uid}', feasible={self.is_feasible}, obj={self.objective_score})>"
