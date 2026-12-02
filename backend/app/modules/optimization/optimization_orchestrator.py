"""Optimization Orchestration, Configuration & PostgreSQL Persistence Service."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from backend.app.models.dataset import Dataset
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.optimization_candidate import OptimizationCandidate
from backend.app.models.optimization_configuration import OptimizationConfiguration
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.train import Train
from backend.app.models.user import User

from backend.app.modules.optimization.objective_config import ObjectiveWeightsConfig, SolverExecutionLimits
from backend.app.modules.optimization.ortools_solver import ortools_cp_sat_solver
from backend.app.modules.optimization.solver_service import optimization_solver as heuristic_solver
from backend.app.modules.optimization.explanation_service import (
    build_baseline_comparison,
    build_candidate_rationale,
)
from backend.app.schemas.optimization import (
    OptimizationConfigUpdateRequest,
    OptimizationReviewRequest,
    OptimizationRunRequest,
)
from backend.app.services.auth_service import record_audit_log
from backend.app.services.maintenance_service import maintenance_service
from backend.app.services.scenario_service import scenario_service
from backend.app.services.track_section_service import track_section_service


class OptimizationRequestError(ValueError):
    """Raised when optimization inputs, dataset validation state, or review arguments are invalid."""


def _new_run_uid() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    return f"OPT-{stamp}-{uuid.uuid4().hex[:6].upper()}"


class OptimizationOrchestrator:
    @staticmethod
    def get_or_create_default_config(db: Session) -> OptimizationConfiguration:
        cfg = db.query(OptimizationConfiguration).filter(OptimizationConfiguration.config_code == "DEFAULT").first()
        if not cfg:
            cfg = OptimizationConfiguration(
                config_code="DEFAULT",
                name="Default Corridor Optimization Profile",
            )
            db.add(cfg)
            db.commit()
            db.refresh(cfg)
        return cfg

    @staticmethod
    def update_config(
        db: Session,
        updates: OptimizationConfigUpdateRequest,
        actor_user: User,
    ) -> OptimizationConfiguration:
        cfg = OptimizationOrchestrator.get_or_create_default_config(db)
        data = updates.model_dump(exclude_unset=True)
        for field, val in data.items():
            if val is not None:
                setattr(cfg, field, val)
        cfg.updated_by_id = actor_user.id
        cfg.updated_at = datetime.now(timezone.utc)
        record_audit_log(
            db,
            action="OPTIMIZATION_CONFIG_UPDATED",
            entity_type="OptimizationConfiguration",
            entity_id=cfg.config_code,
            user_id=actor_user.id,
            details={"updated_fields": list(data.keys())},
        )
        db.commit()
        db.refresh(cfg)
        return cfg

    @staticmethod
    def run_optimization(
        db: Session,
        req: OptimizationRunRequest,
        actor_user: User,
    ) -> OptimizationRun:
        cfg = OptimizationOrchestrator.get_or_create_default_config(db)

        # 1. Validate scenario existence
        scenario = scenario_service.get_scenario_by_id_or_code(req.scenario_id, db)
        if not scenario:
            raise OptimizationRequestError(f"Scenario '{req.scenario_id}' not found.")

        # 2. Enforce Phase 4 Dataset Data Integrity check if dataset_uid supplied
        if req.dataset_uid:
            ds = db.query(Dataset).filter(Dataset.dataset_uid == req.dataset_uid).first()
            if not ds:
                raise OptimizationRequestError(f"Dataset '{req.dataset_uid}' not found.")
            if ds.validation_status == "FAILED" or ds.status in ("VALIDATION_FAILED", "REJECTED", "FAILED"):
                raise OptimizationRequestError(
                    f"Cannot optimize using unvalidated or rejected dataset '{req.dataset_uid}' (status: {ds.status}, validation: {ds.validation_status})."
                )

        # 3. Validate unique task codes and task limits
        task_codes = [t.task_code for t in req.tasks]
        if len(set(task_codes)) != len(task_codes):
            raise OptimizationRequestError("Duplicate task_code values found inside optimization request.")

        weights = req.weights or ObjectiveWeightsConfig(
            w1_train_delay=cfg.w1_train_delay,
            w2_affected_trains=cfg.w2_affected_trains,
            w3_maintenance_conflict=cfg.w3_maintenance_conflict,
            w4_requested_time_deviation=cfg.w4_requested_time_deviation,
            w5_priority_penalty=cfg.w5_priority_penalty,
            w6_schedule_change=cfg.w6_schedule_change,
        )
        limits = req.limits or SolverExecutionLimits(
            time_limit_seconds=cfg.time_limit_seconds,
            granularity_minutes=cfg.granularity_minutes,
            max_candidates_per_task=cfg.max_candidates_per_task,
            max_tasks_per_request=cfg.max_tasks_per_request,
        )

        # 4. Load canonical scheduling data
        maintenance_service.seed_defaults_if_empty(db)
        trains_orm = db.query(Train).filter(Train.scenario_id == scenario.id).all()
        trains_data = [
            {
                "train_number": t.train_number,
                "train_name": t.train_name,
                "category": t.category,
                "priority": t.priority,
                "departure_time": t.departure_time,
                "arrival_time": t.arrival_time,
                "track_section": t.track_section,
                "direction": t.direction,
            }
            for t in trains_orm
        ]

        blocks_orm = db.query(MaintenanceBlock).all()
        blocks_data = [
            {
                "id": b.id,
                "block_code": b.block_code,
                "title": b.title,
                "track_section_id": b.track_section_id,
                "start_time": b.start_time,
                "end_time": b.end_time,
                "status": b.status,
            }
            for b in blocks_orm
        ]

        sections = track_section_service.list_track_sections(db)
        known_section_codes = {s.id for s in sections}
        blocked_section_codes = {s.id for s in sections if s.is_blocked}

        tasks_dicts = [t.model_dump() for t in req.tasks]

        ai_adapter = None
        if req.use_ai_predictions:
            from backend.app.modules.ml.phase5_adapter import Phase5AIAdapter

            ai_adapter = Phase5AIAdapter(
                db=db,
                ai_delay_weight=req.ai_delay_weight,
                ai_risk_weight=req.ai_risk_weight,
            )

        # 5. Execute requested solver
        solver_choice = req.solver_type.upper()
        if solver_choice == "DETERMINISTIC_HEURISTIC":
            solve_out = heuristic_solver.solve_multi_task(
                tasks=tasks_dicts,
                trains=trains_data,
                existing_blocks=blocks_data,
                weights=weights,
                limits=limits,
                horizon_start_time=req.horizon_start_time,
                horizon_end_time=req.horizon_end_time,
                avoid_high_priority_trains=req.avoid_high_priority_trains,
                max_allowed_affected_trains=req.max_allowed_affected_trains,
                allow_unscheduled=req.allow_unscheduled,
                known_section_codes=known_section_codes,
                blocked_section_codes=blocked_section_codes,
                ai_evaluator=ai_adapter,
            )
        elif solver_choice == "OR_TOOLS_CP_SAT":
            solve_out = ortools_cp_sat_solver.solve_multi_task(
                tasks=tasks_dicts,
                trains=trains_data,
                existing_blocks=blocks_data,
                weights=weights,
                limits=limits,
                horizon_start_time=req.horizon_start_time,
                horizon_end_time=req.horizon_end_time,
                avoid_high_priority_trains=req.avoid_high_priority_trains,
                max_allowed_affected_trains=req.max_allowed_affected_trains,
                allow_unscheduled=req.allow_unscheduled,
                known_section_codes=known_section_codes,
                blocked_section_codes=blocked_section_codes,
                ai_evaluator=ai_adapter,
            )
        else:
            raise OptimizationRequestError(
                f"Unsupported solver_type '{req.solver_type}'. Choose 'OR_TOOLS_CP_SAT' or 'DETERMINISTIC_HEURISTIC'."
            )

        # 6. Organize candidates, compute baseline comparison & explanations
        baselines = [c for c in solve_out.all_evaluated_candidates if c.slot.is_requested_baseline]
        baseline_by_task = {b.slot.task_code: b for b in baselines}
        selected_codes = {(s.slot.task_code, s.slot.candidate_code) for s in solve_out.selected_candidates}

        comparison = build_baseline_comparison(
            baselines=baselines,
            selected=solve_out.selected_candidates,
            solver_status=solve_out.solver_status,
        )

        baseline_summary = {
            "task_count": len(baselines),
            "baseline_feasible": comparison["baseline_feasible"],
            "baseline_objective_score": comparison["baseline_objective_score"],
            "baseline_delay_minutes": comparison["baseline_delay_minutes"],
            "baseline_affected_trains": comparison["baseline_affected_trains"],
            "baseline_violations": comparison["baseline_violations"],
        }

        all_warnings = sorted(
            {w for c in solve_out.all_evaluated_candidates for w in c.warnings}
        )
        explanations = list(solve_out.diagnostics)
        explanations.append(comparison["summary"])

        # Select candidates to persist: all selected + all baselines + top feasible + top infeasible diagnostics (capped at 36)
        feasible_others = sorted(
            [
                c
                for c in solve_out.all_evaluated_candidates
                if c.is_feasible
                and (c.slot.task_code, c.slot.candidate_code) not in selected_codes
                and not c.slot.is_requested_baseline
            ],
            key=lambda x: x.total_objective_score,
        )[:12]
        infeasible_samples = [
            c
            for c in solve_out.all_evaluated_candidates
            if not c.is_feasible and not c.slot.is_requested_baseline
        ][:8]

        ordered_to_persist = []
        seen_cands = set()
        for group in (solve_out.selected_candidates, baselines, feasible_others, infeasible_samples):
            for c in group:
                key = (c.slot.task_code, c.slot.candidate_code)
                if key not in seen_cands:
                    seen_cands.add(key)
                    ordered_to_persist.append(c)

        # Rank feasible candidates by objective score (selected first)
        feasible_sorted = sorted(
            [c for c in ordered_to_persist if c.is_feasible],
            key=lambda x: (
                0 if (x.slot.task_code, x.slot.candidate_code) in selected_codes else 1,
                x.total_objective_score,
            ),
        )
        rank_map = {(c.slot.task_code, c.slot.candidate_code): idx + 1 for idx, c in enumerate(feasible_sorted)}

        run_uid = _new_run_uid()
        primary_selected_uid = (
            solve_out.selected_candidates[0].slot.candidate_code if solve_out.selected_candidates else None
        )

        ai_summary = ai_adapter.build_summary() if ai_adapter is not None else None
        if ai_summary:
            all_warnings = sorted(set(all_warnings) | set(ai_summary.get("warnings", [])))
            if ai_summary["used_ai_predictions"]:
                explanations.append(
                    f"Phase 6 AI advisory predictions applied as soft penalty over {ai_summary['candidates_scored']} candidate slots ({ai_summary['classification_badge']}); hard constraints preserved."
                )

        run_obj = OptimizationRun(
            run_uid=run_uid,
            scenario_id=scenario.id,
            scenario_code=scenario.scenario_id,
            scenario_name=scenario.name,
            dataset_uid=req.dataset_uid,
            solver_name=solve_out.solver_name,
            solver_version=solve_out.solver_version,
            solver_status=solve_out.solver_status,
            execution_time_ms=solve_out.execution_time_ms,
            num_decision_variables=solve_out.num_decision_variables,
            num_constraints=solve_out.num_constraints,
            objective_value=solve_out.objective_value,
            request_params_json=req.model_dump(mode="json"),
            weights_json=weights.model_dump(),
            baseline_summary_json=baseline_summary,
            comparison_json=comparison,
            hard_constraints_json=[h.model_dump() for h in solve_out.hard_constraints_summary],
            soft_constraints_json=[s.model_dump() for s in solve_out.soft_constraints_summary],
            explanations_json=explanations,
            warnings_json=all_warnings,
            unscheduled_tasks_json=solve_out.unscheduled_task_codes,
            ai_integration_json=ai_summary,
            selected_candidate_uid=primary_selected_uid,
            review_status="PENDING_REVIEW",
            created_by_id=actor_user.id,
        )
        db.add(run_obj)
        db.flush()

        for c in ordered_to_persist:
            key = (c.slot.task_code, c.slot.candidate_code)
            is_sel = key in selected_codes
            rationale_pair = build_candidate_rationale(c, baseline_by_task.get(c.slot.task_code), is_sel)
            cand_row = OptimizationCandidate(
                run_id=run_obj.id,
                candidate_uid=c.slot.candidate_code,
                task_code=c.slot.task_code,
                task_title=c.task_title,
                track_section_id=c.slot.track_section_id,
                start_time=c.slot.start_time,
                end_time=c.slot.end_time,
                duration_minutes=c.slot.duration_minutes,
                deviation_minutes=c.slot.deviation_minutes,
                is_baseline=c.slot.is_requested_baseline,
                is_selected=is_sel,
                is_feasible=c.is_feasible,
                rank_order=rank_map.get(key, 999),
                solver_status=solve_out.solver_status if is_sel else ("FEASIBLE" if c.is_feasible else "REJECTED"),
                objective_score=c.total_objective_score,
                objective_breakdown_json={
                    "normalized": c.normalized_terms,
                    "weighted": c.weighted_components,
                },
                affected_trains_count=c.affected_trains_count,
                affected_high_priority_count=c.affected_high_priority_count,
                estimated_delay_minutes=c.estimated_delay_minutes,
                max_individual_delay_minutes=c.max_individual_delay_minutes,
                impacted_trains_json=c.impacted_trains,
                hard_constraint_violations_json=c.hard_constraint_violations,
                selection_rationale=rationale_pair["selection_rationale"],
                rejection_reason=rationale_pair["rejection_reason"],
            )
            db.add(cand_row)

        record_audit_log(
            db,
            action="OPTIMIZATION_RUN_EXECUTED",
            entity_type="OptimizationRun",
            entity_id=run_uid,
            user_id=actor_user.id,
            details={
                "scenario_code": scenario.scenario_id,
                "solver": solve_out.solver_name,
                "status": solve_out.solver_status,
                "objective": solve_out.objective_value,
            },
        )
        db.commit()
        db.refresh(run_obj)
        return run_obj

    @staticmethod
    def list_runs(
        db: Session,
        scenario_code: Optional[str] = None,
        limit: int = 30,
        offset: int = 0,
    ) -> List[OptimizationRun]:
        q = db.query(OptimizationRun)
        if scenario_code:
            q = q.filter(OptimizationRun.scenario_code == scenario_code)
        return q.order_by(OptimizationRun.created_at.desc(), OptimizationRun.id.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_run(db: Session, run_uid: str) -> Optional[OptimizationRun]:
        return db.query(OptimizationRun).filter(OptimizationRun.run_uid == run_uid).first()

    @staticmethod
    def review_run(
        db: Session,
        run_obj: OptimizationRun,
        req: OptimizationReviewRequest,
        actor_user: User,
    ) -> OptimizationRun:
        """Records controller review/selection without modifying operational train schedules."""
        status_val = req.review_status.upper()
        if status_val not in ("SELECTED_FOR_REVIEW", "DISMISSED"):
            raise OptimizationRequestError("review_status must be 'SELECTED_FOR_REVIEW' or 'DISMISSED'.")

        cand = (
            db.query(OptimizationCandidate)
            .filter(
                OptimizationCandidate.run_id == run_obj.id,
                OptimizationCandidate.candidate_uid == req.selected_candidate_uid,
            )
            .first()
        )
        if not cand:
            raise OptimizationRequestError(
                f"Candidate '{req.selected_candidate_uid}' not found in optimization run '{run_obj.run_uid}'."
            )
        if status_val == "SELECTED_FOR_REVIEW" and not cand.is_feasible:
            raise OptimizationRequestError(
                f"Cannot select infeasible candidate '{req.selected_candidate_uid}' for review."
            )

        run_obj.selected_candidate_uid = cand.candidate_uid
        run_obj.review_status = status_val
        run_obj.review_notes = req.review_notes
        run_obj.reviewed_by_id = actor_user.id
        run_obj.reviewed_at = datetime.now(timezone.utc)

        record_audit_log(
            db,
            action="OPTIMIZATION_CANDIDATE_REVIEWED",
            entity_type="OptimizationRun",
            entity_id=run_obj.run_uid,
            user_id=actor_user.id,
            details={
                "selected_candidate_uid": cand.candidate_uid,
                "review_status": status_val,
                "notes": req.review_notes,
            },
        )
        db.commit()
        db.refresh(run_obj)
        return run_obj


optimization_orchestrator = OptimizationOrchestrator()
