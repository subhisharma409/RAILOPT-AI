"""TrackSection model representing railway track segments between stations."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class TrackSection(Base):
    __tablename__ = "track_sections"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    section_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    start_station_id: Mapped[int] = mapped_column(Integer, ForeignKey("stations.id"), index=True, nullable=False)
    end_station_id: Mapped[int] = mapped_column(Integer, ForeignKey("stations.id"), index=True, nullable=False)
    length_km: Mapped[float] = mapped_column(Float, nullable=False)
    line_type: Mapped[str] = mapped_column(String(32), default="MAIN", nullable=False)  # MAIN, LOOP, SIDING
    electrification_type: Mapped[str] = mapped_column(String(32), default="25kV AC", nullable=False)
    max_permissible_speed_kmh: Mapped[int] = mapped_column(Integer, default=110, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)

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
    start_station: Mapped["Station"] = relationship("Station", foreign_keys=[start_station_id])  # type: ignore
    end_station: Mapped["Station"] = relationship("Station", foreign_keys=[end_station_id])  # type: ignore

    def __repr__(self) -> str:
        return f"<TrackSection(code='{self.section_code}', blocked={self.is_blocked})>"
