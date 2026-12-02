"""OptimizationConfiguration model storing persisted objective weights and solver bounds."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Float, Integer, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class OptimizationConfiguration(Base):
    __tablename__ = "optimization_configurations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    config_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False, default="DEFAULT")
    name: Mapped[str] = mapped_column(String(128), nullable=False, default="Default Corridor Optimization Profile")

    # Objective Weights
    w1_train_delay: Mapped[float] = mapped_column(Float, default=3.0, nullable=False)
    w2_affected_trains: Mapped[float] = mapped_column(Float, default=2.0, nullable=False)
    w3_maintenance_conflict: Mapped[float] = mapped_column(Float, default=4.0, nullable=False)
    w4_requested_time_deviation: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    w5_priority_penalty: Mapped[float] = mapped_column(Float, default=1.5, nullable=False)
    w6_schedule_change: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)

    # Solver Execution Limits
    time_limit_seconds: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    granularity_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    max_candidates_per_task: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    max_tasks_per_request: Mapped[int] = mapped_column(Integer, default=10, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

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

    updated_by: Mapped[Optional["User"]] = relationship("User", foreign_keys=[updated_by_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<OptimizationConfiguration(code='{self.config_code}', active={self.is_active})>"
