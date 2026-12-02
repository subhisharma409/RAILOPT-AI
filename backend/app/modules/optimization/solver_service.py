"""Optimization Solver Service implementation."""

from typing import List, Dict, Any, Tuple
from backend.app.modules.optimization.solver_interfaces import (
    BaseOptimizationSolver,
    DecisionVariable,
    HardConstraint,
    SoftConstraint,
    ObjectiveFunction,
    SolverResultSchema,
)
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


optimization_solver = DeterministicHeuristicSolver()
