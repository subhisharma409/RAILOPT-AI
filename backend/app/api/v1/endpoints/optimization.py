"""Phase 5 Constraint-Based Optimization API Endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.models.user import User
from backend.app.schemas.optimization import (
    OptimizationConfigResponse,
    OptimizationConfigUpdateRequest,
    OptimizationReviewRequest,
    OptimizationRunDetailResponse,
    OptimizationRunRequest,
    OptimizationRunSummaryResponse,
    OptimizationCandidateResponse,
)
from backend.app.services.auth_service import require_roles
from backend.app.modules.optimization.optimization_orchestrator import (
    optimization_orchestrator,
    OptimizationRequestError,
)

router = APIRouter()


def _to_run_detail(run_obj) -> OptimizationRunDetailResponse:
    sorted_cands = sorted(run_obj.candidates, key=lambda c: (c.rank_order, not c.is_baseline, c.objective_score))
    return OptimizationRunDetailResponse(
        id=run_obj.id,
        run_uid=run_obj.run_uid,
        scenario_code=run_obj.scenario_code,
        scenario_name=run_obj.scenario_name,
        dataset_uid=run_obj.dataset_uid,
        solver_name=run_obj.solver_name,
        solver_version=run_obj.solver_version,
        solver_status=run_obj.solver_status,
        execution_time_ms=run_obj.execution_time_ms,
        num_decision_variables=run_obj.num_decision_variables,
        num_constraints=run_obj.num_constraints,
        objective_value=run_obj.objective_value,
        selected_candidate_uid=run_obj.selected_candidate_uid,
        review_status=run_obj.review_status,
        created_at=run_obj.created_at,
        request_params_json=run_obj.request_params_json,
        weights_json=run_obj.weights_json,
        baseline_summary_json=run_obj.baseline_summary_json,
        comparison_json=run_obj.comparison_json,
        hard_constraints_json=run_obj.hard_constraints_json,
        soft_constraints_json=run_obj.soft_constraints_json,
        explanations_json=run_obj.explanations_json,
        warnings_json=run_obj.warnings_json,
        unscheduled_tasks_json=run_obj.unscheduled_tasks_json,
        ai_integration_json=run_obj.ai_integration_json,
        review_notes=run_obj.review_notes,
        reviewed_at=run_obj.reviewed_at,
        reviewed_by_username=run_obj.reviewed_by.username if run_obj.reviewed_by else None,
        created_by_username=run_obj.created_by.username if run_obj.created_by else None,
        candidates=[OptimizationCandidateResponse.model_validate(c) for c in sorted_cands],
        safety_disclaimer=run_obj.safety_disclaimer,
    )


@router.get("/config", response_model=OptimizationConfigResponse)
def get_optimization_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves active objective weights and bounded solver limits."""
    return optimization_orchestrator.get_or_create_default_config(db)


@router.put("/config", response_model=OptimizationConfigResponse)
def update_optimization_config(
    req: OptimizationConfigUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN")),
):
    """Updates objective weights and solver execution bounds (ADMIN required)."""
    return optimization_orchestrator.update_config(db, req, actor_user=current_user)


@router.post("/run", response_model=OptimizationRunDetailResponse, status_code=status.HTTP_201_CREATED)
def submit_optimization_run(
    req: OptimizationRunRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR")),
):
    """Executes constraint-based optimization over validated scenario data and persists results."""
    try:
        run_obj = optimization_orchestrator.run_optimization(db, req, actor_user=current_user)
        return _to_run_detail(run_obj)
    except OptimizationRequestError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/runs", response_model=List[OptimizationRunSummaryResponse])
def list_optimization_runs(
    scenario_code: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Lists historical optimization runs."""
    return optimization_orchestrator.list_runs(db, scenario_code=scenario_code, limit=limit, offset=offset)


@router.get("/runs/{run_uid}", response_model=OptimizationRunDetailResponse)
def get_optimization_run_detail(
    run_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("ADMIN", "CONTROLLER", "OPERATOR", "AUDITOR")),
):
    """Retrieves complete candidate comparison, objective breakdown, constraints, and explanations for a run."""
    run_obj = optimization_orchestrator.get_run(db, run_uid)
    if not run_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Optimization run '{run_uid}' not found.")
    return _to_run_detail(run_obj)


@router.post("/runs/{run_uid}/review", response_model=OptimizationRunDetailResponse)
def review_optimization_run(
    run_uid: str,
    req: OptimizationReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("CONTROLLER", "ADMIN")),
):
    """Records controller review selection on a candidate without modifying live timetable/maintenance schedules."""
    run_obj = optimization_orchestrator.get_run(db, run_uid)
    if not run_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Optimization run '{run_uid}' not found.")
    try:
        updated = optimization_orchestrator.review_run(db, run_obj, req, actor_user=current_user)
        return _to_run_detail(updated)
    except OptimizationRequestError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
