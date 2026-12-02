"""Controlled Phase 5 Optimization Engine Benchmarks across Small, Medium, and Larger instances."""

import tracemalloc
from backend.app.modules.optimization.objective_config import ObjectiveWeightsConfig, SolverExecutionLimits
from backend.app.modules.optimization.ortools_solver import ortools_cp_sat_solver
from backend.app.modules.optimization.solver_service import optimization_solver as heuristic_solver
from backend.app.services.time_service import minutes_to_time

SECTIONS = [
    "SEC-NDLS-GZB-UP",
    "SEC-NDLS-GZB-DN",
    "SEC-GZB-CNB-UP",
    "SEC-GZB-CNB-DN",
    "SEC-GZB-YARD-LOOP",
]


def _synth_trains(count: int, num_sections: int):
    trains = []
    for i in range(count):
        dep_min = (i * 23) % 1380
        arr_min = (dep_min + 120) % 1440
        trains.append(
            {
                "train_number": f"BM-{1000 + i}",
                "train_name": f"Benchmark Service {i}",
                "category": ["Express", "Passenger", "Freight"][i % 3],
                "priority": ["High", "Medium", "Low"][i % 3],
                "departure_time": minutes_to_time(dep_min),
                "arrival_time": minutes_to_time(arr_min),
                "track_section": SECTIONS[i % num_sections],
            }
        )
    return trains


def _synth_tasks(count: int, num_sections: int):
    tasks = []
    for i in range(count):
        tasks.append(
            {
                "task_code": f"BM-TSK-{i + 1:02d}",
                "title": f"Benchmark Maintenance Task {i + 1}",
                "track_section_id": SECTIONS[i % num_sections],
                "requested_start_time": minutes_to_time((360 + i * 60) % 1440),
                "duration_minutes": 120,
                "priority": ["High", "Medium", "Low"][i % 3],
            }
        )
    return tasks


def run_case(name: str, num_tasks: int, num_sections: int, num_trains: int):
    trains = _synth_trains(num_trains, num_sections)
    tasks = _synth_tasks(num_tasks, num_sections)
    weights = ObjectiveWeightsConfig()
    limits = SolverExecutionLimits(time_limit_seconds=5.0, granularity_minutes=30, max_candidates_per_task=24, max_tasks_per_request=10)
    known_secs = set(SECTIONS[:num_sections])

    tracemalloc.start()
    cp_out = ortools_cp_sat_solver.solve_multi_task(
        tasks=tasks,
        trains=trains,
        existing_blocks=[],
        weights=weights,
        limits=limits,
        known_section_codes=known_secs,
    )
    _, peak_mem_cp = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    h_out = heuristic_solver.solve_multi_task(
        tasks=tasks,
        trains=trains,
        existing_blocks=[],
        weights=weights,
        limits=limits,
        known_section_codes=known_secs,
    )

    print(
        f"[{name}] tasks={num_tasks}, sections={num_sections}, trains={num_trains}, "
        f"candidates={len(cp_out.all_evaluated_candidates)}, vars={cp_out.num_decision_variables}, "
        f"constraints={cp_out.num_constraints}"
    )
    print(
        f"  OR-Tools CP-SAT v{cp_out.solver_version}: status={cp_out.solver_status}, "
        f"time={cp_out.execution_time_ms}ms, obj={cp_out.objective_value}, "
        f"assigned={len(cp_out.selected_candidates)}, peak_tracemalloc_kb={round(peak_mem_cp / 1024, 1)}"
    )
    print(
        f"  Heuristic Fallback: status={h_out.solver_status}, "
        f"time={h_out.execution_time_ms}ms, obj={h_out.objective_value}, "
        f"assigned={len(h_out.selected_candidates)}"
    )


if __name__ == "__main__":
    run_case("Small", num_tasks=1, num_sections=1, num_trains=8)
    run_case("Medium", num_tasks=3, num_sections=3, num_trains=24)
    run_case("Larger", num_tasks=8, num_sections=5, num_trains=120)
