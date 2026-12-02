"""Candidate Window model representing evaluated comparative maintenance slots."""

from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class CandidateWindow(Base):
    __tablename__ = "candidate_windows"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    evaluation_id: Mapped[int] = mapped_column(Integer, ForeignKey("scheduling_evaluations.id", ondelete="CASCADE"), index=True, nullable=False)
    candidate_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # CANDIDATE-A, CANDIDATE-B, CANDIDATE-C
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    start_time: Mapped[str] = mapped_column(String(16), nullable=False)
    end_time: Mapped[str] = mapped_column(String(16), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    feasibility_score: Mapped[int] = mapped_column(Integer, nullable=False)
    total_delay_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    badge: Mapped[str] = mapped_column(String(64), nullable=False)  # RECOMMENDED, FEASIBLE WITH REGULATION, HIGH CONFLICT
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    is_best_choice: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    evaluation: Mapped["SchedulingEvaluation"] = relationship("SchedulingEvaluation", back_populates="candidate_windows")  # type: ignore

    def __repr__(self) -> str:
        return f"<CandidateWindow(code='{self.candidate_code}', score={self.feasibility_score})>"
