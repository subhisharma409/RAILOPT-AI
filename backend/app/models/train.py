"""Train model representing scheduled railway train services."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Integer, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class Train(Base):
    __tablename__ = "trains"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    train_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    scenario_id: Mapped[int] = mapped_column(Integer, ForeignKey("scenarios.id", ondelete="CASCADE"), index=True, nullable=False)
    train_number: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    train_name: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="Express", nullable=False)  # Express, Passenger, Freight, Special
    origin: Mapped[str] = mapped_column(String(32), default="NDLS", nullable=False)
    destination: Mapped[str] = mapped_column(String(32), default="CNB", nullable=False)
    priority: Mapped[str] = mapped_column(String(32), default="Medium", nullable=False)  # High, Medium, Low
    departure_time: Mapped[str] = mapped_column(String(16), nullable=False)  # HH:MM 24h
    arrival_time: Mapped[str] = mapped_column(String(16), nullable=False)  # HH:MM 24h
    track_section: Mapped[str] = mapped_column(String(64), default="SEC-NDLS-GZB-UP", nullable=False)
    direction: Mapped[str] = mapped_column(String(16), default="UP", nullable=False)  # UP, DN
    status: Mapped[str] = mapped_column(String(32), default="SCHEDULED", nullable=False)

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
    scenario: Mapped["Scenario"] = relationship("Scenario", back_populates="trains")  # type: ignore

    __table_args__ = (
        UniqueConstraint("scenario_id", "train_number", name="uq_scenario_train_number"),
    )

    def __repr__(self) -> str:
        return f"<Train(number='{self.train_number}', name='{self.train_name}', dep='{self.departure_time}')>"
