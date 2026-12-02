"""Maintenance Block model representing scheduled or draft maintenance possessions."""

from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class MaintenanceBlock(Base):
    __tablename__ = "maintenance_blocks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    block_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    corridor_name: Mapped[str] = mapped_column(String(128), default="Northern Corridor (NDLS - CNB)", nullable=False)
    track_section_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(16), default="UP", nullable=False)  # UP, DN, BOTH
    maintenance_type: Mapped[str] = mapped_column(String(64), default="Ballast Tamping", nullable=False)
    start_time: Mapped[str] = mapped_column(String(16), nullable=False)  # HH:MM
    end_time: Mapped[str] = mapped_column(String(16), nullable=False)    # HH:MM
    requested_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[str] = mapped_column(String(32), default="High", nullable=False)  # High, Medium, Low
    preferred_alternative: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True, nullable=False)  # DRAFT, VALIDATION_ERROR, FEASIBLE_CANDIDATE, CONFLICT_DETECTED, REQUIRES_REVIEW, APPROVED
    created_by_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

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
    evaluations: Mapped[List["SchedulingEvaluation"]] = relationship("SchedulingEvaluation", back_populates="maintenance_block", cascade="all, delete-orphan")  # type: ignore

    def __repr__(self) -> str:
        return f"<MaintenanceBlock(code='{self.block_code}', status='{self.status}')>"
