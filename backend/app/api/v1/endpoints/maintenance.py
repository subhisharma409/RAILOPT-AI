"""Maintenance block API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.maintenance import (
    MaintenanceBlockCreate,
    MaintenanceBlockUpdate,
    MaintenanceBlockResponse,
)
from backend.app.services.maintenance_service import maintenance_service

router = APIRouter()


@router.get("", response_model=List[MaintenanceBlockResponse])
def list_blocks(
    track_section_id: Optional[str] = Query(None, description="Filter by track section"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by draft status"),
    db: Session = Depends(get_db),
):
    """Retrieves all maintenance blocks and draft possessions."""
    return maintenance_service.list_blocks(db, track_section_id=track_section_id, status=status_filter)


@router.post("", response_model=MaintenanceBlockResponse, status_code=status.HTTP_201_CREATED)
def create_block(data: MaintenanceBlockCreate, db: Session = Depends(get_db)):
    """Creates a new maintenance block draft."""
    return maintenance_service.create_block(data, db)


@router.get("/{block_id}", response_model=MaintenanceBlockResponse)
def get_block(block_id: str, db: Session = Depends(get_db)):
    """Retrieves a maintenance block by database ID or string code."""
    block = maintenance_service.get_block_by_id_or_code(block_id, db)
    if not block:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Maintenance block '{block_id}' not found"
        )
    return block


@router.put("/{block_id}", response_model=MaintenanceBlockResponse)
def update_block(block_id: str, data: MaintenanceBlockUpdate, db: Session = Depends(get_db)):
    """Updates an existing maintenance block draft."""
    block = maintenance_service.get_block_by_id_or_code(block_id, db)
    if not block:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Maintenance block '{block_id}' not found"
        )
    return maintenance_service.update_block(block, data, db)


@router.delete("/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_block(block_id: str, db: Session = Depends(get_db)):
    """Deletes a maintenance block draft."""
    block = maintenance_service.get_block_by_id_or_code(block_id, db)
    if not block:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Maintenance block '{block_id}' not found"
        )
    maintenance_service.delete_block(block, db)
    return None


@router.post("/reset/defaults", response_model=List[MaintenanceBlockResponse])
def reset_blocks(db: Session = Depends(get_db)):
    """Resets maintenance drafts to baseline default configurations."""
    return maintenance_service.reset_to_defaults(db)
