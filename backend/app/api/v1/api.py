"""API v1 router composition."""

from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    health,
    system,
    auth,
    scenarios,
    trains,
    track_sections,
    maintenance,
    scheduling,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(system.router, tags=["System"])
api_router.include_router(auth.router)
api_router.include_router(scenarios.router, prefix="/scenarios", tags=["Scenarios"])
api_router.include_router(trains.router, prefix="/trains", tags=["Trains"])
api_router.include_router(track_sections.router, prefix="/track-sections", tags=["Track Sections"])
api_router.include_router(maintenance.router, prefix="/maintenance-blocks", tags=["Maintenance Blocks"])
api_router.include_router(scheduling.router, prefix="/scheduling", tags=["Scheduling Evaluation"])
