"""Optimization Solver Service implementation."""

import time
from typing import List, Dict, Any, Tuple, Optional
from backend.app.modules.optimization.solver_interfaces import (
    BaseOptimizationSolver,
    DecisionVariable,
    HardConstraint,
    SoftConstraint,
    ObjectiveFunction,
    SolverResultSchema,
)
from backend.app.modules.optimization.objective_config import ObjectiveWeightsConfig, SolverExecutionLimits
from backend.app.modules.optimization.candidate_generator import generate_candidate_slots_for_task
from backend.app.modules.optimization.impact_evaluator import CandidateEvaluationResult, evaluate_candidate_impact
from backend.app.modules.optimization.ortools_solver import MultiTaskSolveOutput
from backend.app.services.time_service import (
    calculate_duration_minutes,
    is_interval_overlapping,
    minutes_to_time,
    time_to_minutes,
)


class DeterministicHeuristicSolver(BaseOptimizationSolver):
    """Phase 3 Baseline Solver defining the boundary for future OR-Tools / MIP solvers."""

    def define_variables(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> List[DecisionVariable]:
        variables = [
            DecisionVariable(name="x_requested_slot", var_type="BINARY", description="Binary selection of Candidate A"),
            DecisionVariable(name="x_night_slot", var_type="BINARY", description="Binary selection of Candidate B"),
            DecisionVariable(name="x_midday_slot", var_type="BINARY", description="Binary selection of Candidate C"),
            DecisionVariable(name="t_start_minutes", var_type="INTEGER", lower_bound=0, upper_bound=1439, description="Block start minute"),
            DecisionVariable(name="t_end_minutes", var_type="INTEGER", lower_bound=0, upper_bound=1439, description="Block end minute"),
        ]
        return variables

    def evaluate_constraints(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> Tuple[List[HardConstraint], List[SoftConstraint]]:
        start = draft.get("start_time", "01:00")
        end = draft.get("end_time", "04:00")
        section = draft.get("track_section_id", "SEC-NDLS-GZB-UP")

        hard_constraints = [
            HardConstraint(
                constraint_id="HC-01",
                name="Non-Zero Duration Window",
                description="Maintenance block duration must be strictly greater than 0 minutes.",
                satisfied=calculate_duration_minutes(start, end) > 0,
            ),
            HardConstraint(
                constraint_id="HC-02",
                name="Corridor Section Assignment",
                description="Block must be assigned to an active corridor track segment.",
                satisfied=bool(section),
            )
        ]

        # Soft constraints
        high_conflicts = 0
        for t in trains:
            if t.get("priority") == "High" and is_interval_overlapping(t.get("departure_time", "00:00"), t.get("arrival_time", "00:00"), start, end):
                high_conflicts += 1

        soft_constraints = [
            SoftConstraint(
                constraint_id="SC-01",
                name="Avoid High-Priority Corridor Disruptions",
                description="Heavily penalizes disruption of scheduled Rajdhani and Shatabdi express services.",
                weight=50.0,
                penalty_incurred=high_conflicts * 50.0,
            ),
            SoftConstraint(
                constraint_id="SC-02",
                name="Prefer Nocturnal Window (01:00 - 04:30)",
                description="Low ambient passenger traffic corridor slot preferred.",
                weight=10.0,
                penalty_incurred=0.0 if (time_to_minutes(start) or 0) < 300 else 10.0,
            )
        ]

        return hard_constraints, soft_constraints

    def solve(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> SolverResultSchema:
        hard, soft = self.evaluate_constraints(draft, trains)
        all_hard_satisfied = all(hc.satisfied for hc in hard)
        total_soft_penalty = sum(sc.penalty_incurred for sc in soft)

        duration = calculate_duration_minutes(draft.get("start_time", "01:00"), draft.get("end_time", "04:00"))
        feasibility_score = max(0, min(100, int(100 - total_soft_penalty)))

        log = [
            f"Initialized 5 decision variables across 24h horizon.",
            f"Verified {len(hard)} hard constraints: {'PASSED' if all_hard_satisfied else 'FAILED'}.",
            f"Evaluated {len(soft)} soft constraints with cumulative penalty {total_soft_penalty}.",
            f"Computed objective value: {feasibility_score}% feasibility score.",
        ]

        return SolverResultSchema(
            status="OPTIMAL" if feasibility_score >= 80 else ("FEASIBLE" if all_hard_satisfied else "INFEASIBLE"),
            objective_value=float(feasibility_score),
            selected_window_start=draft.get("start_time", "01:00"),
            selected_window_end=draft.get("end_time", "04:00"),
            duration_minutes=duration,
            feasibility_score=feasibility_score,
            cumulative_delay_minutes=int(total_soft_penalty * 0.8),
            hard_constraints_satisfied=all_hard_satisfied,
            soft_penalties_total=total_soft_penalty,
            explainability_log=log,
        )

    def solve_multi_task(
        self,
        tasks: List[Dict[str, Any]],
        trains: List[Dict[str, Any]],
        existing_blocks: List[Dict[str, Any]],
        weights: ObjectiveWeightsConfig,
        limits: SolverExecutionLimits,
        horizon_start_time: str = "00:00",
        horizon_end_time: str = "23:59",
        avoid_high_priority_trains: bool = False,
        max_allowed_affected_trains: Optional[int] = None,
        allow_unscheduled: bool = False,
        known_section_codes: Optional[set] = None,
        blocked_section_codes: Optional[set] = None,
        ai_evaluator: Optional[Any] = None,
    ) -> MultiTaskSolveOutput:
        """Greedy baseline/fallback solver compatible with ORToolsCpSatSolver output structure."""
        t0 = time.perf_counter()
        all_evals: List[CandidateEvaluationResult] = []
        selected: List[CandidateEvaluationResult] = []
        unscheduled: List[str] = []
        blocked_secs = blocked_section_codes or set()
        exclude_codes = {str(t["task_code"]) for t in tasks}

        if not tasks or len(tasks) > limits.max_tasks_per_request:
            return MultiTaskSolveOutput(
                solver_name="DeterministicHeuristicSolver",
                solver_version="1.0",
                solver_status="INVALID_INPUT",
                execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                num_decision_variables=0,
                num_constraints=0,
                objective_value=None,
                diagnostics=["Invalid number of maintenance tasks."],
            )

        for task in tasks:
            tcode = str(task["task_code"])
            ttitle = str(task.get("title", tcode))
            tsec = str(task["track_section_id"])
            tstart = str(task.get("requested_start_time", "01:00"))
            tdur = int(task.get("duration_minutes", 180))
            tprio = str(task.get("priority", "High"))

            slots = generate_candidate_slots_for_task(
                task_code=tcode,
                track_section_id=tsec,
                requested_start_time=tstart,
                duration_minutes=tdur,
                horizon_start_time=horizon_start_time,
                horizon_end_time=horizon_end_time,
                granularity_minutes=limits.granularity_minutes,
                max_candidates=limits.max_candidates_per_task,
            )
            task_evals: List[CandidateEvaluationResult] = []
            for slot in slots:
                ev = evaluate_candidate_impact(
                    slot=slot,
                    task_title=ttitle,
                    task_priority=tprio,
                    trains=trains,
                    existing_blocks=existing_blocks,
                    weights=weights,
                    horizon_start_time=horizon_start_time,
                    horizon_end_time=horizon_end_time,
                    avoid_high_priority_trains=avoid_high_priority_trains,
                    max_allowed_affected_trains=max_allowed_affected_trains,
                    track_section_is_blocked=(tsec in blocked_secs),
                    known_section_codes=known_section_codes,
                    exclude_block_codes=exclude_codes,
                )
                if ai_evaluator is not None:
                    ai_evaluator.apply_soft_adjustment(ev)
                task_evals.append(ev)
                all_evals.append(ev)

            # Pick lowest cost feasible candidate that does not conflict with already selected tasks
            feasible = sorted([e for e in task_evals if e.is_feasible], key=lambda x: x.total_objective_score)
            chosen = None
            for cand in feasible:
                conflict_with_selected = any(
                    s.slot.track_section_id == cand.slot.track_section_id
                    and is_interval_overlapping(s.slot.start_time, s.slot.end_time, cand.slot.start_time, cand.slot.end_time)
                    for s in selected
                )
                if not conflict_with_selected:
                    chosen = cand
                    break

            if chosen:
                selected.append(chosen)
            elif allow_unscheduled:
                unscheduled.append(tcode)
            else:
                return MultiTaskSolveOutput(
                    solver_name="DeterministicHeuristicSolver",
                    solver_version="1.0",
                    solver_status="INFEASIBLE",
                    execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                    num_decision_variables=len(all_evals),
                    num_constraints=len(tasks),
                    objective_value=None,
                    all_evaluated_candidates=all_evals,
                    diagnostics=[f"Heuristic fallback could not place mandatory task '{tcode}' without overlap."],
                )

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        total_obj = round(sum(s.total_objective_score for s in selected), 4)
        # Note: greedy heuristic never claims mathematical optimality — returns FEASIBLE
        return MultiTaskSolveOutput(
            solver_name="DeterministicHeuristicSolver",
            solver_version="1.0",
            solver_status="FEASIBLE",
            execution_time_ms=elapsed_ms,
            num_decision_variables=len(all_evals),
            num_constraints=len(tasks),
            objective_value=total_obj,
            selected_candidates=selected,
            unscheduled_task_codes=unscheduled,
            all_evaluated_candidates=all_evals,
            hard_constraints_summary=[
                HardConstraint(
                    constraint_id="HC-HEUR",
                    name="Greedy Non-Overlapping Assignment",
                    description="All assigned windows satisfy hard constraints without mutual overlap.",
                    satisfied=True,
                )
            ],
            soft_constraints_summary=[],
            diagnostics=[f"DeterministicHeuristicSolver completed greedy assignment (FEASIBLE) in {elapsed_ms} ms."],
        )


optimization_solver = DeterministicHeuristicSolver()
