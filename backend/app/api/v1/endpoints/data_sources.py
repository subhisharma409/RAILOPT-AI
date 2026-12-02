"""Data Source management API endpoints with explicit RBAC enforcement."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.ingestion import (
    DataSourceCreate,
    DataSourceUpdate,
    DataSourceResponse,
)
from backend.app.services.data_source_service import data_source_service
from backend.app.services.auth_service import require_roles

router = APIRouter()


@router.get("", response_model=List[DataSourceResponse])
def list_data_sources(
    source_type: Optional[str] = Query(None, description="Filter by source_type"),
    category: Optional[str] = Query(None, description="Filter by dataset_category"),
    active_only: bool = Query(False, description="Only active sources"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Lists registered railway data sources."""
    return data_source_service.list_sources(
        db, source_type=source_type, category=category, active_only=active_only
    )


@router.post("", response_model=DataSourceResponse, status_code=status.HTTP_201_CREATED)
def create_data_source(
    data: DataSourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Registers a new data source (ADMIN role required)."""
    try:
        return data_source_service.create_source(data, user_id=current_user.id, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/{source_id}", response_model=DataSourceResponse)
def get_data_source(
    source_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves metadata for a specific data source."""
    source = data_source_service.get_by_id_or_identifier(source_id, db)
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"DataSource '{source_id}' not found.")
    return source


@router.put("/{source_id}", response_model=DataSourceResponse)
def update_data_source(
    source_id: str,
    data: DataSourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Updates data source metadata (ADMIN role required)."""
    source = data_source_service.get_by_id_or_identifier(source_id, db)
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"DataSource '{source_id}' not found.")
    return data_source_service.update_source(source, data, user_id=current_user.id, db=db)


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_data_source(
    source_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Deletes a data source if referential integrity permits (ADMIN role required)."""
    source = data_source_service.get_by_id_or_identifier(source_id, db)
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"DataSource '{source_id}' not found.")
    try:
        data_source_service.delete_source(source, user_id=current_user.id, db=db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
