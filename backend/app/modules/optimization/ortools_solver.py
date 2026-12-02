"""Google OR-Tools CP-SAT Constraint-Based Optimization Solver Adapter.

Conforms to BaseOptimizationSolver and executes bounded, reproducible binary-assignment
constraint programming over candidate maintenance windows.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import ortools
from ortools.sat.python import cp_model

from backend.app.modules.optimization.solver_interfaces import (
    BaseOptimizationSolver,
    DecisionVariable,
    HardConstraint,
    SoftConstraint,
    SolverResultSchema,
)
from backend.app.modules.optimization.objective_config import (
    ObjectiveWeightsConfig,
    SolverExecutionLimits,
    CP_SAT_COST_SCALE,
)
from backend.app.modules.optimization.candidate_generator import generate_candidate_slots_for_task
from backend.app.modules.optimization.impact_evaluator import (
    CandidateEvaluationResult,
    evaluate_candidate_impact,
)
from backend.app.services.time_service import is_interval_overlapping, calculate_duration_minutes


@dataclass
class MultiTaskSolveOutput:
    solver_name: str
    solver_version: str
    solver_status: str  # OPTIMAL, FEASIBLE, INFEASIBLE, UNKNOWN, TIME_LIMIT_REACHED, INVALID_INPUT, SOLVER_ERROR
    execution_time_ms: float
    num_decision_variables: int
    num_constraints: int
    objective_value: Optional[float]
    selected_candidates: List[CandidateEvaluationResult] = field(default_factory=list)
    unscheduled_task_codes: List[str] = field(default_factory=list)
    all_evaluated_candidates: List[CandidateEvaluationResult] = field(default_factory=list)
    hard_constraints_summary: List[HardConstraint] = field(default_factory=list)
    soft_constraints_summary: List[SoftConstraint] = field(default_factory=list)
    diagnostics: List[str] = field(default_factory=list)


class ORToolsCpSatSolver(BaseOptimizationSolver):
    """Primary constraint-based mathematical optimizer backed by Google OR-Tools CP-SAT."""

    SOLVER_NAME = "OR-Tools CP-SAT"

    @property
    def solver_version(self) -> str:
        return getattr(ortools, "__version__", "9.x")

    def define_variables(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> List[DecisionVariable]:
        slots = generate_candidate_slots_for_task(
            task_code=draft.get("block_code", "BLK-01"),
            track_section_id=draft.get("track_section_id", "SEC-NDLS-GZB-UP"),
            requested_start_time=draft.get("start_time", "01:00"),
            duration_minutes=calculate_duration_minutes(draft.get("start_time", "01:00"), draft.get("end_time", "04:00")) or 180,
            granularity_minutes=60,
            max_candidates=24,
        )
        return [
            DecisionVariable(
                name=f"x[{s.task_code},{s.candidate_code}]",
                var_type="BINARY",
                lower_bound=0.0,
                upper_bound=1.0,
                description=f"Assign {s.task_code} to {s.start_time}-{s.end_time} on {s.track_section_id}",
            )
            for s in slots
        ]

    def evaluate_constraints(
        self, draft: Dict[str, Any], trains: List[Dict[str, Any]]
    ) -> Tuple[List[HardConstraint], List[SoftConstraint]]:
        start = draft.get("start_time", "01:00")
        end = draft.get("end_time", "04:00")
        dur = calculate_duration_minutes(start, end)
        section = draft.get("track_section_id", "SEC-NDLS-GZB-UP")
        hard = [
            HardConstraint(
                constraint_id="HC-DUR",
                name="Positive Duration & Horizon Bounds",
                description="Maintenance window duration must be strictly positive (1..1440 mins).",
                satisfied=0 < dur <= 1440,
            ),
            HardConstraint(
                constraint_id="HC-SEC",
                name="Track Section Compatibility",
                description="Maintenance block must reference a valid corridor track section.",
                satisfied=bool(section),
            ),
        ]
        soft = [
            SoftConstraint(
                constraint_id="SC-DELAY",
                name="Minimize Weighted Train Delay",
                description="Minimizes normalized cumulative delay across overlapping services.",
                weight=3.0,
                penalty_incurred=0.0,
            )
        ]
        return hard, soft

    def solve(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> SolverResultSchema:
        """Single-task BaseOptimizationSolver adapter entrypoint."""
        dur = calculate_duration_minutes(draft.get("start_time", "01:00"), draft.get("end_time", "04:00")) or 180
        task = {
            "task_code": draft.get("block_code", "BLK-01"),
            "title": draft.get("title", "Maintenance Task"),
            "track_section_id": draft.get("track_section_id", "SEC-NDLS-GZB-UP"),
            "requested_start_time": draft.get("start_time", "01:00"),
            "duration_minutes": dur,
            "priority": draft.get("priority", "High"),
        }
        out = self.solve_multi_task(
            tasks=[task],
            trains=trains,
            existing_blocks=[],
            weights=ObjectiveWeightsConfig(),
            limits=SolverExecutionLimits(),
        )
        if not out.selected_candidates:
            return SolverResultSchema(
                status=out.solver_status if out.solver_status in ("OPTIMAL", "FEASIBLE", "INFEASIBLE") else "INFEASIBLE",
                solver_algorithm=f"{self.SOLVER_NAME} v{self.solver_version}",
                objective_value=0.0,
                selected_window_start=draft.get("start_time", "01:00"),
                selected_window_end=draft.get("end_time", "04:00"),
                duration_minutes=dur,
                feasibility_score=0,
                cumulative_delay_minutes=0,
                hard_constraints_satisfied=False,
                soft_penalties_total=0.0,
                explainability_log=out.diagnostics,
            )

        best = out.selected_candidates[0]
        feas_score = max(0, min(100, int(round(100.0 - min(100.0, best.total_objective_score * 10.0)))))
        return SolverResultSchema(
            status=out.solver_status if out.solver_status in ("OPTIMAL", "FEASIBLE", "INFEASIBLE") else "FEASIBLE",
            solver_algorithm=f"{self.SOLVER_NAME} v{self.solver_version}",
            objective_value=best.total_objective_score,
            selected_window_start=best.slot.start_time,
            selected_window_end=best.slot.end_time,
            duration_minutes=best.slot.duration_minutes,
            feasibility_score=feas_score,
            cumulative_delay_minutes=best.estimated_delay_minutes,
            hard_constraints_satisfied=True,
            soft_penalties_total=best.total_objective_score,
            explainability_log=out.diagnostics,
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
        force_time_limit_seconds: Optional[float] = None,
        ai_evaluator: Optional[Any] = None,
    ) -> MultiTaskSolveOutput:
        """Solves exact binary-assignment CP-SAT model across 1..N maintenance tasks."""
        t0 = time.perf_counter()
        diagnostics: List[str] = []
        all_evals: List[CandidateEvaluationResult] = []
        evals_by_task: Dict[str, List[CandidateEvaluationResult]] = {}

        if not tasks or len(tasks) > limits.max_tasks_per_request:
            return MultiTaskSolveOutput(
                solver_name=self.SOLVER_NAME,
                solver_version=self.solver_version,
                solver_status="INVALID_INPUT",
                execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                num_decision_variables=0,
                num_constraints=0,
                objective_value=None,
                diagnostics=[f"Task count ({len(tasks)}) must be between 1 and {limits.max_tasks_per_request}."],
            )

        blocked_secs = blocked_section_codes or set()
        exclude_codes = {str(t["task_code"]) for t in tasks}

        # Step 1: Generate and evaluate candidate windows per task
        for task in tasks:
            tcode = str(task["task_code"])
            ttitle = str(task.get("title", tcode))
            tsec = str(task["track_section_id"])
            tstart = str(task.get("requested_start_time", "01:00"))
            tdur = int(task.get("duration_minutes", 180))
            tprio = str(task.get("priority", "High"))

            if tdur <= 0 or tdur > 1440:
                return MultiTaskSolveOutput(
                    solver_name=self.SOLVER_NAME,
                    solver_version=self.solver_version,
                    solver_status="INVALID_INPUT",
                    execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                    num_decision_variables=0,
                    num_constraints=0,
                    objective_value=None,
                    diagnostics=[f"Task '{tcode}' has invalid duration {tdur}m (must be 1..1440)."],
                )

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
            evals_by_task[tcode] = task_evals

        # Step 2: Build CP-SAT Model
        model = cp_model.CpModel()
        x_vars: Dict[Tuple[str, str], cp_model.IntVar] = {}
        u_vars: Dict[str, cp_model.IntVar] = {}
        objective_terms: List[cp_model.LinearExpr] = []
        constraint_count = 0

        hard_summary: List[HardConstraint] = []
        feasible_counts: Dict[str, int] = {}

        for task in tasks:
            tcode = str(task["task_code"])
            feasible_cands = [e for e in evals_by_task[tcode] if e.is_feasible]
            feasible_counts[tcode] = len(feasible_cands)

            task_var_list: List[cp_model.IntVar] = []
            for ev in feasible_cands:
                var = model.NewBoolVar(f"x_{tcode}_{ev.slot.candidate_code}")
                x_vars[(tcode, ev.slot.candidate_code)] = var
                task_var_list.append(var)
                objective_terms.append(ev.integer_cp_sat_cost * var)

            if allow_unscheduled:
                u_var = model.NewBoolVar(f"u_{tcode}")
                u_vars[tcode] = u_var
                prio_mult = 3 if task.get("priority") == "High" else (2 if task.get("priority") == "Medium" else 1)
                unsched_cost = max(1, int(round((10.0 + weights.w5_priority_penalty * prio_mult) * CP_SAT_COST_SCALE)))
                objective_terms.append(unsched_cost * u_var)
                model.Add(sum(task_var_list) + u_var == 1)
                constraint_count += 1
            else:
                if not task_var_list:
                    # Immediate domain infeasibility with clear explanation before CP-SAT solve
                    diagnostics.append(
                        f"Task '{tcode}' on section '{task['track_section_id']}' has 0 feasible windows among {len(evals_by_task[tcode])} evaluated candidates."
                    )
                    sample_reasons = list(
                        {v for e in evals_by_task[tcode] for v in e.hard_constraint_violations}
                    )[:4]
                    diagnostics.extend(sample_reasons)
                    hard_summary.append(
                        HardConstraint(
                            constraint_id=f"HC-ASSIGN-{tcode}",
                            name=f"Mandatory Window Assignment ({tcode})",
                            description="Each mandatory task must have at least one feasible candidate window.",
                            satisfied=False,
                            violation_details="; ".join(sample_reasons),
                        )
                    )
                    return MultiTaskSolveOutput(
                        solver_name=self.SOLVER_NAME,
                        solver_version=self.solver_version,
                        solver_status="INFEASIBLE",
                        execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                        num_decision_variables=len(x_vars),
                        num_constraints=constraint_count,
                        objective_value=None,
                        all_evaluated_candidates=all_evals,
                        hard_constraints_summary=hard_summary,
                        diagnostics=diagnostics,
                    )
                model.Add(sum(task_var_list) == 1)
                constraint_count += 1

        # Cross-task pairwise exclusivity constraints on identical track sections
        task_codes = [str(t["task_code"]) for t in tasks]
        for idx_a in range(len(task_codes)):
            for idx_b in range(idx_a + 1, len(task_codes)):
                t_a = task_codes[idx_a]
                t_b = task_codes[idx_b]
                feas_a = [e for e in evals_by_task[t_a] if e.is_feasible]
                feas_b = [e for e in evals_by_task[t_b] if e.is_feasible]
                for ea in feas_a:
                    for eb in feas_b:
                        if ea.slot.track_section_id != eb.slot.track_section_id:
                            continue
                        if is_interval_overlapping(
                            ea.slot.start_time, ea.slot.end_time, eb.slot.start_time, eb.slot.end_time
                        ):
                            va = x_vars[(t_a, ea.slot.candidate_code)]
                            vb = x_vars[(t_b, eb.slot.candidate_code)]
                            model.Add(va + vb <= 1)
                            constraint_count += 1

        model.Minimize(sum(objective_terms))

        # Step 3: Execute bounded CP-SAT Solver
        solver = cp_model.CpSolver()
        eff_limit = force_time_limit_seconds if force_time_limit_seconds is not None else limits.time_limit_seconds
        solver.parameters.max_time_in_seconds = eff_limit
        solver.parameters.num_search_workers = limits.num_search_workers
        solver.parameters.random_seed = limits.random_seed

        try:
            raw_status = solver.Solve(model)
        except Exception as exc:
            return MultiTaskSolveOutput(
                solver_name=self.SOLVER_NAME,
                solver_version=self.solver_version,
                solver_status="SOLVER_ERROR",
                execution_time_ms=round((time.perf_counter() - t0) * 1000, 2),
                num_decision_variables=len(x_vars) + len(u_vars),
                num_constraints=constraint_count,
                objective_value=None,
                all_evaluated_candidates=all_evals,
                diagnostics=[f"CP-SAT execution failed safely: {exc}"],
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

        if raw_status == cp_model.OPTIMAL:
            mapped_status = "OPTIMAL"
        elif raw_status == cp_model.FEASIBLE:
            mapped_status = "FEASIBLE"
        elif raw_status == cp_model.INFEASIBLE:
            mapped_status = "INFEASIBLE"
        elif raw_status == cp_model.MODEL_INVALID:
            mapped_status = "INVALID_INPUT"
        elif raw_status == cp_model.UNKNOWN:
            mapped_status = "TIME_LIMIT_REACHED" if (solver.WallTime() >= eff_limit * 0.9 or eff_limit <= 0.01) else "UNKNOWN"
        else:
            mapped_status = "UNKNOWN"

        if mapped_status not in ("OPTIMAL", "FEASIBLE"):
            diagnostics.append(
                f"{self.SOLVER_NAME} returned status {mapped_status} in {elapsed_ms} ms "
                f"(variables={len(x_vars) + len(u_vars)}, constraints={constraint_count})."
            )
            if mapped_status == "INFEASIBLE":
                diagnostics.append(
                    "Multiple mandatory maintenance tasks may have mutually overlapping feasible windows on the same track section."
                )
            return MultiTaskSolveOutput(
                solver_name=self.SOLVER_NAME,
                solver_version=self.solver_version,
                solver_status=mapped_status,
                execution_time_ms=elapsed_ms,
                num_decision_variables=len(x_vars) + len(u_vars),
                num_constraints=constraint_count,
                objective_value=None,
                all_evaluated_candidates=all_evals,
                hard_constraints_summary=[
                    HardConstraint(
                        constraint_id="HC-SOLVE",
                        name="Joint Feasibility",
                        description="All mandatory tasks must be assigned non-overlapping feasible windows.",
                        satisfied=False,
                        violation_details="No mutually compatible assignment exists under active constraints.",
                    )
                ],
                diagnostics=diagnostics,
            )

        # Extract solution
        selected: List[CandidateEvaluationResult] = []
        unscheduled: List[str] = []
        for task in tasks:
            tcode = str(task["task_code"])
            if tcode in u_vars and solver.Value(u_vars[tcode]) == 1:
                unscheduled.append(tcode)
                continue
            for ev in evals_by_task[tcode]:
                var = x_vars.get((tcode, ev.slot.candidate_code))
                if var is not None and solver.Value(var) == 1:
                    selected.append(ev)
                    break

        total_obj = round(sum(s.total_objective_score for s in selected), 4)
        diagnostics.append(
            f"{self.SOLVER_NAME} v{self.solver_version} completed with status {mapped_status} "
            f"in {elapsed_ms} ms ({len(selected)} task(s) assigned, {len(unscheduled)} unscheduled)."
        )

        hard_summary = [
            HardConstraint(
                constraint_id="HC-DUR",
                name="Positive Duration & Planning Horizon",
                description="All selected candidate windows fit within horizon with valid duration.",
                satisfied=True,
            ),
            HardConstraint(
                constraint_id="HC-EX-BLK",
                name="Existing Maintenance Conflict Exclusion",
                description="No selected window overlaps existing confirmed/active maintenance blocks.",
                satisfied=True,
            ),
            HardConstraint(
                constraint_id="HC-MULTI-TASK",
                name="Same-Section Task Mutual Exclusivity",
                description="No two tasks assigned on identical track sections overlap in time.",
                satisfied=True,
            ),
        ]
        soft_summary = [
            SoftConstraint(
                constraint_id="SC-DELAY",
                name="Cumulative Train Delay Penalty",
                description="Weighted normalized delay across impacted scheduled train services.",
                weight=weights.w1_train_delay,
                penalty_incurred=round(sum(s.weighted_components.get("train_delay_cost", 0.0) for s in selected), 4),
            ),
            SoftConstraint(
                constraint_id="SC-AFFECTED",
                name="Impacted Train Count Penalty",
                description="Weighted normalized count of train movements intersecting the block window.",
                weight=weights.w2_affected_trains,
                penalty_incurred=round(sum(s.weighted_components.get("affected_trains_cost", 0.0) for s in selected), 4),
            ),
            SoftConstraint(
                constraint_id="SC-DEVIATION",
                name="Requested Window Deviation Penalty",
                description="Weighted circular time distance away from controller's requested slot.",
                weight=weights.w4_requested_time_deviation,
                penalty_incurred=round(sum(s.weighted_components.get("requested_time_deviation_cost", 0.0) for s in selected), 4),
            ),
        ]

        return MultiTaskSolveOutput(
            solver_name=self.SOLVER_NAME,
            solver_version=self.solver_version,
            solver_status=mapped_status,
            execution_time_ms=elapsed_ms,
            num_decision_variables=len(x_vars) + len(u_vars),
            num_constraints=constraint_count,
            objective_value=total_obj,
            selected_candidates=selected,
            unscheduled_task_codes=unscheduled,
            all_evaluated_candidates=all_evals,
            hard_constraints_summary=hard_summary,
            soft_constraints_summary=soft_summary,
            diagnostics=diagnostics,
        )


ortools_cp_sat_solver = ORToolsCpSatSolver()
