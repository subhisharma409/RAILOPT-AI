"""Track section and station topology endpoints."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.track_section import TrackSectionResponse, StationResponse
from backend.app.services.track_section_service import track_section_service

router = APIRouter()


@router.get("", response_model=List[TrackSectionResponse])
def list_track_sections(db: Session = Depends(get_db)):
    """Retrieves all corridor track sections with loop siding and electrification metadata."""
    return track_section_service.list_track_sections(db)


@router.get("/stations/all", response_model=List[StationResponse])
def list_stations(db: Session = Depends(get_db)):
    """Retrieves all standard corridor stations/junctions."""
    return track_section_service.list_stations(db)


@router.get("/{section_id}", response_model=TrackSectionResponse)
def get_track_section(section_id: str, db: Session = Depends(get_db)):
    """Retrieves details of a specific track section by ID."""
    sec = track_section_service.get_track_section_by_id(section_id, db)
    if not sec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Track section '{section_id}' not found"
        )
    return sec
