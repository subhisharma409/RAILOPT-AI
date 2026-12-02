"""Train timetable API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.train import (
    TrainCreate,
    TrainUpdate,
    TrainResponse,
    TrainBulkImportRequest,
    TrainBulkImportResponse,
)
from backend.app.services.train_service import train_service
from backend.app.services.scenario_service import scenario_service

router = APIRouter()


@router.get("", response_model=List[TrainResponse])
def list_trains(
    scenario_id: Optional[str] = Query(None, description="Integer ID or scenario string code (e.g. SCEN-01)"),
    search: Optional[str] = Query(None, description="Search term matching train number or name"),
    category: Optional[str] = Query(None, description="Express, Passenger, Freight, or Special"),
    direction: Optional[str] = Query(None, description="UP or DN"),
    priority: Optional[str] = Query(None, description="High, Medium, or Low"),
    track_section: Optional[str] = Query(None, description="Track section code"),
    sort_by: str = Query("departure_time", description="Field to sort by"),
    sort_order: str = Query("asc", description="asc or desc"),
    db: Session = Depends(get_db),
):
    """Retrieves trains with search, filter, and sort options."""
    scen = None
    if scenario_id:
        scen = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scen:
        all_scens = scenario_service.list_scenarios(db)
        if all_scens:
            scen = scenario_service.get_scenario_by_id_or_code(all_scens[0].scenario_id, db)

    if not scen:
        return []

    return train_service.list_trains(
        db=db,
        scenario_id=scen.id,
        search=search,
        category=category,
        direction=direction,
        priority=priority,
        track_section=track_section,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.post("", response_model=TrainResponse, status_code=status.HTTP_201_CREATED)
def create_train(
    data: TrainCreate,
    scenario_id: Optional[str] = Query(None, description="Target scenario id"),
    db: Session = Depends(get_db),
):
    """Adds a new train service to a scenario."""
    scen = None
    if scenario_id:
        scen = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scen:
        all_scens = scenario_service.list_scenarios(db)
        if all_scens:
            scen = scenario_service.get_scenario_by_id_or_code(all_scens[0].scenario_id, db)

    if not scen:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active scenario available")

    try:
        return train_service.create_train(db, scen.id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{train_id}", response_model=TrainResponse)
def get_train(train_id: int, db: Session = Depends(get_db)):
    """Retrieves a specific train by database ID."""
    train = train_service.get_train_by_id(db, train_id)
    if not train:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Train #{train_id} not found")
    return train


@router.put("/{train_id}", response_model=TrainResponse)
def update_train(train_id: int, data: TrainUpdate, db: Session = Depends(get_db)):
    """Updates train service fields."""
    train = train_service.get_train_by_id(db, train_id)
    if not train:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Train #{train_id} not found")
    return train_service.update_train(db, train, data)


@router.delete("/{train_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_train(train_id: int, db: Session = Depends(get_db)):
    """Removes a train from its timetable scenario."""
    train = train_service.get_train_by_id(db, train_id)
    if not train:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Train #{train_id} not found")
    train_service.delete_train(db, train)
    return None


@router.post("/bulk-import", response_model=TrainBulkImportResponse)
def bulk_import_trains(
    req: TrainBulkImportRequest,
    scenario_id: Optional[str] = Query(None, description="Target scenario id"),
    db: Session = Depends(get_db),
):
    """Bulk imports train services from parsed CSV or JSON."""
    scen = None
    if scenario_id:
        scen = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scen:
        all_scens = scenario_service.list_scenarios(db)
        if all_scens:
            scen = scenario_service.get_scenario_by_id_or_code(all_scens[0].scenario_id, db)

    if not scen:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No active scenario available")

    return train_service.bulk_import_trains(db, scen.id, req)
