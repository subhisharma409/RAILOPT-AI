"""Schemas package export."""

from backend.app.schemas.health import HealthResponse, ReadinessResponse
from backend.app.schemas.system import SystemInfoResponse
from backend.app.schemas.train import (
    TrainBase,
    TrainCreate,
    TrainUpdate,
    TrainResponse,
    TrainBulkImportRequest,
    TrainBulkImportResponse,
)
from backend.app.schemas.scenario import (
    ScenarioBase,
    ScenarioCreate,
    ScenarioUpdate,
    ScenarioSummary,
    ScenarioDetail,
)
from backend.app.schemas.track_section import (
    TrackSectionResponse,
    StationResponse,
)
from backend.app.schemas.maintenance import (
    MaintenanceBlockBase,
    MaintenanceBlockCreate,
    MaintenanceBlockUpdate,
    MaintenanceBlockResponse,
)
from backend.app.schemas.scheduling import (
    EvaluationRequest,
    EvaluationResponse,
    CandidateWindowsResponse,
    CandidateWindowSchema,
    ImpactedTrainDetail,
    DraftCollisionDetail,
)
from backend.app.schemas.auth import (
    Token,
    TokenPayload,
    LoginRequest,
    UserResponse,
)

__all__ = [
    "HealthResponse",
    "ReadinessResponse",
    "SystemInfoResponse",
    "TrainBase",
    "TrainCreate",
    "TrainUpdate",
    "TrainResponse",
    "TrainBulkImportRequest",
    "TrainBulkImportResponse",
    "ScenarioBase",
    "ScenarioCreate",
    "ScenarioUpdate",
    "ScenarioSummary",
    "ScenarioDetail",
    "TrackSectionResponse",
    "StationResponse",
    "MaintenanceBlockBase",
    "MaintenanceBlockCreate",
    "MaintenanceBlockUpdate",
    "MaintenanceBlockResponse",
    "EvaluationRequest",
    "EvaluationResponse",
    "CandidateWindowsResponse",
    "CandidateWindowSchema",
    "ImpactedTrainDetail",
    "DraftCollisionDetail",
    "Token",
    "TokenPayload",
    "LoginRequest",
    "UserResponse",
]

from backend.app.schemas.ingestion import (
    DataSourceCreate,
    DataSourceUpdate,
    DataSourceResponse,
    ValidationIssueResponse,
    DataQualityMetricsResponse,
    DatasetSummaryResponse,
    DatasetDetailResponse,
    DatasetPreviewRow,
    DatasetPreviewResponse,
    DatasetValidationReportResponse,
    DatasetRejectRequest,
    DatasetApproveRequest,
    DatasetImportRequest,
    DatasetImportResultResponse,
    DatasetHistoryEntryResponse,
)

from backend.app.schemas.optimization import (
    OptimizationTaskInput,
    OptimizationRunRequest,
    OptimizationConfigResponse,
    OptimizationConfigUpdateRequest,
    OptimizationCandidateResponse,
    OptimizationRunSummaryResponse,
    OptimizationRunDetailResponse,
    OptimizationReviewRequest,
)
from backend.app.schemas.ml import (
    TrainModelRequest,
    TrainAllRequest,
    MLModelResponse,
    TrainDelayPredictionRequest,
    ScenarioDelayPredictionRequest,
    TrafficDensityForecastRequest,
    MaintenanceImpactPredictionRequest,
    AnomalyDetectRequest,
    MLPredictionRecordResponse,
    RecordActualOutcomeRequest,
    MLMonitoringResponse,
    OptimizationCompareRequest,
)
