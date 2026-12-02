"""DatasetValidationIssue model storing granular validation findings per dataset record."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Text, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from backend.app.database.base import Base


class DatasetValidationIssue(Base):
    __tablename__ = "dataset_validation_issues"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rule_id: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    category: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )  # STRUCTURAL, REFERENTIAL, DOMAIN_CONSISTENCY, DATA_QUALITY
    severity: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # ERROR, WARNING, INFO
    row_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    record_identifier: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    field_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    raw_value: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_correction: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="validation_issues")  # type: ignore

    def __repr__(self) -> str:
        return f"<DatasetValidationIssue(rule='{self.rule_id}', severity='{self.severity}', row={self.row_number})>"
