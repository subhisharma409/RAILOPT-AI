"""System metadata and configuration information endpoint."""

from fastapi import APIRouter
from backend.app.core.config import settings
from backend.app.schemas.system import SystemInfoResponse

router = APIRouter()


@router.get(
    "/system/info",
    response_model=SystemInfoResponse,
    summary="System Information",
    description="Returns safe application metadata, environment profile, and safety boundaries.",
)
def get_system_info() -> SystemInfoResponse:
    return SystemInfoResponse(
        project_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        api_prefix=settings.API_V1_PREFIX,
        docs_url="/docs",
        safety_disclaimer=settings.SAFETY_NOTICE,
        supported_data_sources=["SYNTHETIC", "AUTHORIZED_API", "MANUAL_CSV"],
    )
