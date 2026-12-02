# RailOpt AI — Phase 5 Solver Integration & Status Mapping

**Document Version:** 1.0.0  
**Primary Solver:** Google OR-Tools CP-SAT (`ortools==9.15.6755`)  
**Fallback Solver:** `DeterministicHeuristicSolver` (`1.0`)  

---

## 1. Compatibility & Dependency Verification

- **Python Runtime:** Python `3.13.7` (64-bit Windows)
- **Dependency:** `ortools==9.15.6755` pinned in `backend/requirements.txt` and verified via `from ortools.sat.python import cp_model`.
- **Architectural Boundary:** Both `ORToolsCpSatSolver` (`backend/app/modules/optimization/ortools_solver.py`) and `DeterministicHeuristicSolver` (`backend/app/modules/optimization/solver_service.py`) implement `BaseOptimizationSolver` (`solver_interfaces.py`).

---

## 2. Bounded & Reproducible Execution

To guarantee bounded API execution and reproducible behavior:
- `max_time_in_seconds`: Configurable `0.5s .. 30.0s` (default `5.0s`).
- `num_search_workers`: Configurable `1 .. 4` (default `1` for deterministic single-thread reproducibility).
- `random_seed`: Fixed default `42`.
- `max_candidates_per_task`: Default `24` (max `48`).
- `max_tasks_per_request`: Default `10` (max `20`).

Execution remains synchronous within these strict limits; no external Celery/Redis broker was added outside the approved architecture.

---

## 3. Exact Solver Status Mapping

| Raw OR-Tools / Validation Outcome | RailOpt Solver Status | Meaning & UI Handling |
| :--- | :--- | :--- |
| `cp_model.OPTIMAL` | `OPTIMAL` | Mathematically proven minimum cost under configured candidate set & constraints |
| `cp_model.FEASIBLE` | `FEASIBLE` | Valid constraint-satisfying schedule found before time limit, optimality not proven (Heuristic fallback always reports `FEASIBLE`, never `OPTIMAL`) |
| `cp_model.INFEASIBLE` (or $F_i = \emptyset$ for mandatory task) | `INFEASIBLE` | No valid assignment exists without violating hard constraints; diagnostics list blocked tasks/reasons |
| `cp_model.UNKNOWN` (at/near time limit) | `TIME_LIMIT_REACHED` | Bounded wall-clock cap reached without finding a feasible assignment |
| `cp_model.UNKNOWN` (otherwise) | `UNKNOWN` | Solver halted inconclusively |
| `cp_model.MODEL_INVALID` or bad parameters | `INVALID_INPUT` | Invalid duration (`<= 0`), duplicate task codes, or rejected dataset |
| Unexpected solver exception | `SOLVER_ERROR` | Safe error returned without leaking stack traces |
