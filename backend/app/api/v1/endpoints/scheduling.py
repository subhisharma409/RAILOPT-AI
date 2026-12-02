"""Scheduling evaluation and conflict simulation API endpoints."""

from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.schemas.scheduling import (
    EvaluationRequest,
    EvaluationResponse,
    CandidateWindowsResponse,
)
from backend.app.services.scheduling_service import scheduling_service
from backend.app.services.maintenance_service import maintenance_service
from backend.app.services.scenario_service import scenario_service

router = APIRouter()


@router.post("/evaluate", response_model=EvaluationResponse)
def evaluate_scheduling_draft(
    req: EvaluationRequest,
    db: Session = Depends(get_db),
):
    """Evaluates a proposed maintenance block draft against scheduled services on the corridor.
    Simulates track occupancy conflicts and estimated passenger/freight delay penalties.
    """
    evaluation = scheduling_service.evaluate_draft(
        draft=req.block_draft,
        db=db,
        scenario_id_str=req.scenario_id,
    )

    # If the draft has a matching block in the DB, persist the evaluation
    if req.block_draft.block_code:
        block = maintenance_service.get_block_by_id_or_code(req.block_draft.block_code, db)
        if block:
            # Update block status in DB
            block.status = evaluation.status
            db.commit()
            scen = scenario_service.get_scenario_by_id_or_code(req.scenario_id, db) if req.scenario_id else None
            scheduling_service.persist_evaluation_result(db, block.id, evaluation, scenario_id=scen.id if scen else None)

    return evaluation


@router.post("/candidates", response_model=CandidateWindowsResponse)
def generate_candidate_windows(
    req: EvaluationRequest,
    db: Session = Depends(get_db),
):
    """Generates and ranks three candidate maintenance windows (Candidates A, B, C)
    with comparative mathematical disruption scores and dispatcher rationales.
    """
    return scheduling_service.generate_candidate_windows(
        draft=req.block_draft,
        db=db,
        scenario_id_str=req.scenario_id,
    )
