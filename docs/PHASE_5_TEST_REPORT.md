# RailOpt AI — Phase 5 Automated Test & Benchmark Report

**Document Version:** 1.0.0  
**Date:** 2026-12-02  
**Total Automated Tests:** **118** (`56` Backend Pytest + `62` Frontend Vitest)  
**Passing:** **118 / 118 (100%)**  

---

## 1. Backend Test Suite (`python -m pytest backend/tests -v`)

- **Result:** `56 passed, 8 warnings in 36.83s` (exit code `0`)
- **Mathematical Model & OR-Tools Solver (`test_phase5_math_and_solver.py` — 5/5 PASSED):**
  - `test_overnight_horizon_and_candidate_generation`: Verified midnight-crossing horizon (`22:00`–`06:00`), cyclic time distance, and baseline inclusion.
  - `test_ortools_finds_optimal_low_delay_slot_and_respects_existing_blocks`: Verified `OPTIMAL` status, zero delay selection over `06:00` Shatabdi overlap, and non-overlap with `BLK-CONFIRMED` (`02:00`–`05:00`).
  - `test_objective_weight_sensitivity`: Verified monotonic weight sensitivity when shifting between $W_1$ (delay) and $W_4$ (time deviation).
  - `test_multi_task_same_section_non_overlapping`: Verified mutually non-overlapping slot assignments across 2 mandatory tasks on `SEC-NDLS-GZB-UP`.
  - `test_infeasible_and_optional_unscheduled_and_timeout_handling`: Verified `INFEASIBLE` diagnostics, `allow_unscheduled=True` optional assignment, `INVALID_INPUT` rejection, deterministic reproducibility, and `DeterministicHeuristicSolver` `FEASIBLE` fallback.
- **Optimization API, RBAC & E2E Persistence (`test_phase5_api_and_security.py` — 3/3 PASSED):**
  - Verified explicit RBAC matrix (`401` unauthenticated, `403` vs `200/201` across `ADMIN`, `CONTROLLER`, `OPERATOR`, `AUDITOR`).
  - Verified `POST /run` $\rightarrow$ `GET /runs/{uid}` $\rightarrow$ non-mutation of existing `Train` & `MaintenanceBlock` tables.
  - Verified `HC-DATA` rejection of failed Phase 4 dataset (`400 Bad Request`) and honest `INFEASIBLE` API response.
- **PostgreSQL 18 Integration (`test_postgres_integration.py` — 7/7 PASSED):**
  - Verified live PostgreSQL 18 connection (`127.0.0.1:5433`), all 20 public tables, Alembic head `3d00024259e4`, transactional `OptimizationRun` & `OptimizationCandidate` persistence, and `ON DELETE CASCADE`.
- **Phase 1–4 Regression Tests (41/41 PASSED):** All Phase 1–4 endpoints, ingestion, validation, RBAC, and scheduling tests pass unchanged.

---

## 2. Frontend Test Suite (`npm --prefix frontend test -- --run`)

- **Result:** `Test Files 10 passed (10) | Tests 62 passed (62) in 36.87s` (exit code `0`)
- **Phase 5 Workbench (`frontend/src/test/optimization.test.jsx` — 3/3 PASSED):**
  - Offline backend warning, controller auth + `POST /optimization/run` execution, Candidate Time-Slot Comparison Matrix, Objective Breakdown, Constraint Checks & Explainability, `Select for Review` workflow without schedule mutation, and `AUDITOR` RBAC restriction.
- **Phase 2–4 Regression Suites (59/59 PASSED):** All 10 route loading checks, navigation, dashboard integration, scenarios, timetables, scheduling, components, API client, and Phase 4 dataset management tests pass.

---

## 3. Production Build (`npm --prefix frontend run build`)

- **Result:** `✓ built in 31.67s` (`2222 modules transformed`, `0` errors)
- Code-split chunk for `/optimization`: `dist/assets/Optimization-BIJt3mMp.js` (`33.54 kB`, gzip `8.86 kB`).

---

## 4. Controlled Optimization Benchmarks (`python -m scripts.benchmark_phase5`)

Measured on `Python 3.13.7` with `ortools==9.15.6755` (`granularity=30m`, `max_candidates_per_task=24`, `time_limit=5.0s`, `num_search_workers=1`, `random_seed=42`):

| Instance | Tasks | Sections | Trains | Candidates | Vars | Constraints | Solver | Status | Exec Time | Objective | Assigned | Peak `tracemalloc` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **Small** | 1 | 1 | 8 | 24 | 24 | 1 | OR-Tools CP-SAT v9.15.6755 | `OPTIMAL` | `206.86 ms` | `0.0000` | 1 | `108.8 KB` |
| **Small** | 1 | 1 | 8 | 24 | - | - | Heuristic Fallback | `FEASIBLE` | `9.27 ms` | `0.0000` | 1 | - |
| **Medium** | 3 | 3 | 24 | 72 | 72 | 3 | OR-Tools CP-SAT v9.15.6755 | `OPTIMAL` | `194.18 ms` | `2.7500` | 3 | `237.2 KB` |
| **Medium** | 3 | 3 | 24 | 72 | - | - | Heuristic Fallback | `FEASIBLE` | `17.21 ms` | `2.7500` | 3 | - |
| **Larger** | 8 | 5 | 120 | 192 | 192 | 419 | OR-Tools CP-SAT v9.15.6755 | `OPTIMAL` | `1094.35 ms` | `23.2333` | 8 | `681.4 KB` |
| **Larger** | 8 | 5 | 120 | 192 | - | - | Heuristic Fallback | `FEASIBLE` | `109.72 ms` | `23.5667` | 8 | - |

*Scalability Observation:* In the Larger multi-task instance (8 tasks, 5 sections, 120 trains, 419 pairwise overlap constraints), OR-Tools CP-SAT finds a mathematically proven `OPTIMAL` solution (`23.2333`) strictly outperforming the greedy heuristic (`23.5667`) in `1.09s`. Pairwise mutual-exclusivity constraints scale as $O(N_{\text{tasks\_per\_section}}^2 \cdot M^2)$; for larger corridor networks (>10 tasks per section), a time-indexed or interval-overlap `NoOverlap` formulation and async worker queue should be evaluated in future scaling phases.
