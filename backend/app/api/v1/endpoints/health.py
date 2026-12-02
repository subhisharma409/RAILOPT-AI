"""Health and readiness check endpoints."""

from datetime import datetime, timezone
from fastapi import APIRouter, status, Response
from backend.app.core.config import settings
from backend.app.database.session import check_db_connection
from backend.app.schemas.health import HealthResponse, ReadinessResponse, DatabaseStatus

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application Health Check",
    description="Returns basic liveness status of the RailOpt AI backend service.",
)
def get_health() -> HealthResponse:
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version=settings.VERSION,
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Application Readiness Check",
    description="Verifies downstream database connectivity and service readiness.",
)
def get_readiness(response: Response) -> ReadinessResponse:
    db_status_dict = check_db_connection()
    is_ready = db_status_dict["connected"]

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status="ready" if is_ready else "unready",
        ready=is_ready,
        timestamp=datetime.now(timezone.utc).isoformat(),
        database=DatabaseStatus(
            connected=db_status_dict["connected"],
            latency_ms=db_status_dict["latency_ms"],
            dialect=db_status_dict["dialect"],
            error=db_status_dict["error"],
        ),
    )
