"""Scenario API endpoints."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.scenario import ScenarioCreate, ScenarioUpdate, ScenarioSummary, ScenarioDetail
from backend.app.services.scenario_service import scenario_service

router = APIRouter()


@router.get("", response_model=List[ScenarioSummary])
def list_scenarios(db: Session = Depends(get_db)):
    """Retrieves all available timetable scenarios with train counts."""
    return scenario_service.list_scenarios(db)


@router.post("", response_model=ScenarioDetail, status_code=status.HTTP_201_CREATED)
def create_scenario(data: ScenarioCreate, db: Session = Depends(get_db)):
    """Creates a new custom timetable scenario."""
    scenario = scenario_service.create_scenario(data, db)
    return scenario


@router.get("/{scenario_id}", response_model=ScenarioDetail)
def get_scenario(scenario_id: str, db: Session = Depends(get_db)):
    """Retrieves a scenario by integer ID or string code (e.g. SCEN-01)."""
    scenario = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    return scenario


@router.put("/{scenario_id}", response_model=ScenarioDetail)
def update_scenario(scenario_id: str, data: ScenarioUpdate, db: Session = Depends(get_db)):
    """Updates scenario metadata."""
    scenario = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    return scenario_service.update_scenario(scenario, data, db)


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scenario(scenario_id: str, db: Session = Depends(get_db)):
    """Deletes a custom scenario. Baseline default scenarios cannot be deleted."""
    scenario = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    if scenario.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Baseline default scenarios cannot be deleted"
        )
    scenario_service.delete_scenario(scenario, db)
    return None


@router.post("/{scenario_id}/duplicate", response_model=ScenarioDetail, status_code=status.HTTP_201_CREATED)
def duplicate_scenario(scenario_id: str, db: Session = Depends(get_db)):
    """Clones an existing scenario and all its associated train services."""
    scenario = scenario_service.get_scenario_by_id_or_code(scenario_id, db)
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    return scenario_service.duplicate_scenario(scenario, db)


@router.post("/reset/defaults", response_model=List[ScenarioSummary])
def reset_scenarios(db: Session = Depends(get_db)):
    """Resets all scenarios to factory baseline default configurations."""
    return scenario_service.reset_to_defaults(db)
