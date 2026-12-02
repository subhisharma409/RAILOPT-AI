"""Data ingestion architectural boundaries and provider interfaces for Phase 1.

These abstract contracts define how future phases will ingest, validate,
and normalize synthetic timetables and authorized external data sources
without coupling business logic to external providers.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    SYNTHETIC = "SYNTHETIC"
    AUTHORIZED_API = "AUTHORIZED_API"
    MANUAL_CSV = "MANUAL_CSV"
    TIMETABLE_FEED = "TIMETABLE_FEED"


class QualityStatus(str, Enum):
    RAW = "RAW"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    FAILED = "FAILED"


class DatasetMetadata(BaseModel):
    """Source metadata tracking provenance and quality assurance."""
    source_type: SourceType
    source_identifier: str = Field(..., description="Unique alphanumeric identifier for the data feed")
    collection_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of ingest",
    )
    dataset_version: str = Field(default="1.0.0")
    data_quality_status: QualityStatus = Field(default=QualityStatus.RAW)
    validation_status: bool = Field(default=False)
    record_count: int = Field(default=0)
    extra_attributes: Optional[Dict[str, Any]] = None


class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    validated_record_count: int = 0


class NormalizedRailwayPayload(BaseModel):
    stations: List[Dict[str, Any]] = Field(default_factory=list)
    track_sections: List[Dict[str, Any]] = Field(default_factory=list)
    timetables: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: DatasetMetadata


class BaseDataProvider(ABC):
    """Abstract base class for all railway timetable and network providers."""

    @abstractmethod
    def fetch_records(self, **kwargs) -> List[Dict[str, Any]]:
        """Retrieves raw data records from the underlying feed or generator."""
        pass

    @abstractmethod
    def get_metadata(self) -> DatasetMetadata:
        """Returns provenance metadata for the active dataset."""
        pass


class SyntheticDataProvider(BaseDataProvider):
    """Generator interface for synthetic railway test scenarios.
    
    Full generator logic to be expanded in Phase 2.
    """

    def __init__(self, scenario_id: str = "SYNTH-CORRIDOR-01", version: str = "1.0.0"):
        self.scenario_id = scenario_id
        self.version = version

    def fetch_records(self, **kwargs) -> List[Dict[str, Any]]:
        # Phase 1 boundary stub
        return []

    def get_metadata(self) -> DatasetMetadata:
        return DatasetMetadata(
            source_type=SourceType.SYNTHETIC,
            source_identifier=self.scenario_id,
            dataset_version=self.version,
            data_quality_status=QualityStatus.VALIDATED,
            validation_status=True,
            record_count=0,
        )


class RealDataProvider(BaseDataProvider):
    """Contract for authorized real railway dataset adapters.
    
    Strict Safety Constraint: Only reads verified authorized feeds.
    Does not interact with live interlocking or signaling.
    """

    def __init__(self, provider_id: str, feed_version: str = "1.0.0"):
        self.provider_id = provider_id
        self.feed_version = feed_version

    def fetch_records(self, **kwargs) -> List[Dict[str, Any]]:
        # Phase 1 boundary stub
        return []

    def get_metadata(self) -> DatasetMetadata:
        return DatasetMetadata(
            source_type=SourceType.AUTHORIZED_API,
            source_identifier=self.provider_id,
            dataset_version=self.feed_version,
            data_quality_status=QualityStatus.RAW,
            validation_status=False,
            record_count=0,
        )


class DataValidationService:
    """Validates structure, types, and operational bounds of ingested feeds."""

    def validate_dataset(self, raw_data: List[Dict[str, Any]], schema_type: str) -> ValidationResult:
        if not raw_data:
            return ValidationResult(is_valid=True, validated_record_count=0)
        # Structural check stub for Phase 1
        return ValidationResult(
            is_valid=True,
            validated_record_count=len(raw_data),
        )


class RailwayDataNormalizer:
    """Normalizes heterogeneous input formats (CSV, JSON, APIs) into standard domain models."""

    def normalize(self, raw_data: List[Dict[str, Any]], metadata: DatasetMetadata) -> NormalizedRailwayPayload:
        return NormalizedRailwayPayload(
            stations=[],
            track_sections=[],
            timetables=[],
            metadata=metadata,
        )
