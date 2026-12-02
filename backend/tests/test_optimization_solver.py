"""Optimization Solver Architectural Foundation Unit Tests."""

import pytest
from backend.app.modules.optimization.solver_interfaces import (
    DecisionVariable,
    HardConstraint,
    SoftConstraint,
    ObjectiveFunction,
    SolverResultSchema,
)
from backend.app.modules.optimization.solver_service import DeterministicHeuristicSolver


def test_solver_decision_variable_and_constraints():
    var = DecisionVariable(
        name="block_start_minute",
        var_type="INTEGER",
        lower_bound=60.0,
        upper_bound=240.0,
        description="Candidate maintenance block start in minutes from midnight",
    )
    assert var.name == "block_start_minute"
    assert var.lower_bound == 60.0

    hard_c = HardConstraint(
        constraint_id="HC-TEST-01",
        name="no_active_occupancy_overlap",
        description="Maintenance possession cannot overlap with train occupancy without regulation",
        satisfied=True,
    )
    assert hard_c.satisfied is True

    soft_c = SoftConstraint(
        constraint_id="SC-TEST-01",
        name="minimize_cumulative_delay",
        description="Penalize train regulation delay proportionally to priority",
        weight=2.5,
        penalty_incurred=150.0,
    )
    assert soft_c.weight == 2.5


def test_deterministic_heuristic_solver_execution():
    solver = DeterministicHeuristicSolver()
    draft = {
        "title": "Ballast Tamping",
        "block_code": "BLK-NDLS-GZB-01",
        "track_section_id": "SEC-NDLS-GZB-UP",
        "direction": "UP",
        "maintenance_type": "Track Renewal",
        "start_time": "01:00",
        "end_time": "04:30",
        "priority": "High",
    }
    trains = [
        {
            "train_number": "12001",
            "departure_time": "06:00",
            "arrival_time": "10:30",
            "priority": "High",
        }
    ]
    result = solver.solve(draft, trains)
    assert isinstance(result, SolverResultSchema)
    assert result.status in ["OPTIMAL", "FEASIBLE"]
    assert result.selected_window_start == "01:00"
    assert result.disclaimer == "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"
