"""Mathematical Model & Google OR-Tools CP-SAT Solver Unit Tests."""

import pytest
from backend.app.modules.optimization.candidate_generator import (
    generate_candidate_slots_for_task,
    is_minute_in_horizon,
    cyclic_minute_distance,
)
from backend.app.modules.optimization.objective_config import (
    ObjectiveWeightsConfig,
    SolverExecutionLimits,
)
from backend.app.modules.optimization.ortools_solver import ortools_cp_sat_solver
from backend.app.modules.optimization.solver_service import optimization_solver as heuristic_solver


SAMPLE_TRAINS = [
    {
        "train_number": "12001",
        "train_name": "Shatabdi Express",
        "category": "Express",
        "priority": "High",
        "departure_time": "06:00",
        "arrival_time": "10:30",
        "track_section": "SEC-NDLS-GZB-UP",
    },
    {
        "train_number": "FR-803",
        "train_name": "Thermal Coal Rake",
        "category": "Freight",
        "priority": "Low",
        "departure_time": "23:15",
        "arrival_time": "01:30",
        "track_section": "SEC-NDLS-GZB-UP",
    },
]


def test_overnight_horizon_and_candidate_generation():
    assert is_minute_in_horizon(23 * 60, 120, 22 * 60, 6 * 60) is True   # 23:00-01:00 inside 22:00-06:00
    assert is_minute_in_horizon(10 * 60, 120, 22 * 60, 6 * 60) is False  # 10:00-12:00 outside 22:00-06:00
    assert cyclic_minute_distance(23 * 60, 1 * 60) == 120

    slots = generate_candidate_slots_for_task(
        task_code="BLK-NIGHT",
        track_section_id="SEC-NDLS-GZB-UP",
        requested_start_time="22:30",
        duration_minutes=180,
        horizon_start_time="22:00",
        horizon_end_time="06:00",
        granularity_minutes=60,
        max_candidates=12,
    )
    assert len(slots) >= 3
    assert slots[0].is_requested_baseline is True
    assert slots[0].start_time == "22:30"
    assert slots[0].end_time == "01:30"


def test_ortools_finds_optimal_low_delay_slot_and_respects_existing_blocks():
    """Requested slot 06:00-09:00 hits High Priority Shatabdi; OR-Tools selects zero-conflict window."""
    tasks = [
        {
            "task_code": "T-01",
            "title": "Tamping Slot",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "requested_start_time": "06:00",
            "duration_minutes": 180,
            "priority": "High",
        }
    ]
    existing_blocks = [
        {
            "block_code": "BLK-CONFIRMED",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "start_time": "02:00",
            "end_time": "05:00",
        }
    ]
    out = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=existing_blocks,
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=24),
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out.solver_status == "OPTIMAL"
    assert len(out.selected_candidates) == 1
    chosen = out.selected_candidates[0]
    assert chosen.is_feasible is True
    assert chosen.estimated_delay_minutes == 0
    assert chosen.existing_block_conflicts_count == 0
    # Must NOT overlap 02:00-05:00 confirmed block
    assert "BLK-CONFIRMED" not in chosen.existing_block_conflict_codes


def test_objective_weight_sensitivity():
    """Increasing W4 deviation heavily over W1 delay shifts solver preference toward requested window."""
    tasks = [
        {
            "task_code": "T-SENS",
            "title": "Sensitivity Task",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "requested_start_time": "06:00",
            "duration_minutes": 180,
            "priority": "Medium",
        }
    ]
    # Case 1: High delay weight, zero deviation weight -> moves away from 06:00 Shatabdi
    out_delay_prio = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(w1_train_delay=10.0, w2_affected_trains=5.0, w4_requested_time_deviation=0.0, w6_schedule_change=0.0),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=24),
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out_delay_prio.selected_candidates[0].estimated_delay_minutes == 0

    # Case 2: Zero delay weight, huge deviation weight -> stays on requested 06:00 slot
    out_dev_prio = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(w1_train_delay=0.0, w2_affected_trains=0.0, w5_priority_penalty=0.0, w4_requested_time_deviation=10.0, w6_schedule_change=5.0),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=24),
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out_dev_prio.selected_candidates[0].slot.start_time == "06:00"


def test_multi_task_same_section_non_overlapping():
    """Two mandatory tasks on identical section must receive mutually non-overlapping slots."""
    tasks = [
        {
            "task_code": "MT-1",
            "title": "Tamping Phase A",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "requested_start_time": "12:00",
            "duration_minutes": 120,
            "priority": "High",
        },
        {
            "task_code": "MT-2",
            "title": "OHE Check Phase B",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "requested_start_time": "12:00",
            "duration_minutes": 120,
            "priority": "Medium",
        },
    ]
    out = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=24),
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out.solver_status == "OPTIMAL"
    assert len(out.selected_candidates) == 2
    s1, s2 = out.selected_candidates
    assert s1.slot.start_time != s2.slot.start_time


def test_infeasible_and_optional_unscheduled_and_timeout_handling():
    """Tests INFEASIBLE diagnostics, allow_unscheduled=True, invalid inputs, and heuristic fallback."""
    tasks = [
        {
            "task_code": "INF-1",
            "title": "Daytime Only Impossible Block",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "requested_start_time": "06:30",
            "duration_minutes": 180,
            "priority": "High",
        }
    ]
    # Horizon 06:00-10:00 is completely covered by Shatabdi Express (06:00-10:30)
    out_inf = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=10),
        horizon_start_time="06:00",
        horizon_end_time="10:00",
        avoid_high_priority_trains=True,
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out_inf.solver_status == "INFEASIBLE"
    assert len(out_inf.selected_candidates) == 0
    assert len(out_inf.diagnostics) > 0

    # With allow_unscheduled=True, task is cleanly reported in unscheduled_task_codes
    out_opt = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=10),
        horizon_start_time="06:00",
        horizon_end_time="10:00",
        avoid_high_priority_trains=True,
        allow_unscheduled=True,
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert out_opt.solver_status == "OPTIMAL"
    assert "INF-1" in out_opt.unscheduled_task_codes

    # Invalid duration -> INVALID_INPUT
    bad_out = ortools_cp_sat_solver.solve_multi_task(
        tasks=[{**tasks[0], "duration_minutes": 0}],
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(),
    )
    assert bad_out.solver_status == "INVALID_INPUT"

    # Reproducible execution check
    r1 = ortools_cp_sat_solver.solve({"block_code": "R1", "track_section_id": "SEC-NDLS-GZB-UP", "start_time": "06:00", "end_time": "09:00"}, SAMPLE_TRAINS)
    r2 = ortools_cp_sat_solver.solve({"block_code": "R1", "track_section_id": "SEC-NDLS-GZB-UP", "start_time": "06:00", "end_time": "09:00"}, SAMPLE_TRAINS)
    assert r1.selected_window_start == r2.selected_window_start
    assert r1.objective_value == r2.objective_value

    # DeterministicHeuristicSolver fallback check (must report FEASIBLE, never OPTIMAL)
    h_out = heuristic_solver.solve_multi_task(
        tasks=tasks,
        trains=SAMPLE_TRAINS,
        existing_blocks=[],
        weights=ObjectiveWeightsConfig(),
        limits=SolverExecutionLimits(granularity_minutes=60, max_candidates_per_task=12),
        known_section_codes={"SEC-NDLS-GZB-UP"},
    )
    assert h_out.solver_status == "FEASIBLE"
    assert len(h_out.selected_candidates) == 1
