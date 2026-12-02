"""OptimizationRun model persisting solver executions, diagnostics, baseline comparisons, and human reviews."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import String, Integer, Float, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    run_uid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    scenario_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("scenarios.id", ondelete="SET NULL"), index=True, nullable=True
    )
    scenario_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    scenario_name: Mapped[str] = mapped_column(String(128), nullable=False)
    dataset_uid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    # Solver Execution Metadata
    solver_name: Mapped[str] = mapped_column(String(64), nullable=False)
    solver_version: Mapped[str] = mapped_column(String(32), nullable=False)
    solver_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    execution_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    num_decision_variables: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    num_constraints: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Traceable Input Snapshot & Results
    request_params_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    weights_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    baseline_summary_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    comparison_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    hard_constraints_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    soft_constraints_json: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    explanations_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    warnings_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    unscheduled_tasks_json: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    ai_integration_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # Review State (does NOT mutate operational schedules)
    selected_candidate_uid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="PENDING_REVIEW", index=True, nullable=False)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    safety_disclaimer: Mapped[str] = mapped_column(
        String(255),
        default="SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    created_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by_id])  # type: ignore
    reviewed_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[reviewed_by_id])  # type: ignore
    candidates: Mapped[List["OptimizationCandidate"]] = relationship(
        "OptimizationCandidate", back_populates="run", cascade="all, delete-orphan"
    )  # type: ignore

    def __repr__(self) -> str:
        return f"<OptimizationRun(uid='{self.run_uid}', status='{self.solver_status}', obj={self.objective_value})>"
