# RailOpt AI — Phase 5 Optimization System Architecture

**Document Version:** 1.0.0  
**Phase:** Phase 5 of 8 (*Advanced Railway Maintenance Scheduling & Constraint-Based Optimization Engine*)  
**Date:** 2026-12-02  
**Status:** IMPLEMENTED & VERIFIED  

---

## 1. Architectural Overview

Phase 5 integrates a modular, explainable, constraint-based maintenance optimization engine (`Google OR-Tools CP-SAT v9.15.6755` alongside the retained `DeterministicHeuristicSolver` fallback) directly on top of Phase 1–4 PostgreSQL domain models, validated datasets, and React 18 UI components.

```
+----------------------------------------------------------------------------------------+
|                        FRONTEND OPTIMIZATION WORKBENCH                                 |
|  Route: /optimization (`frontend/src/pages/Optimization/index.jsx`)                    |
|  - RBAC Session & Offline Detection                                                    |
|  - OptimizationRequestPanel (Scenario, Multi-Task Builder, Horizon, Restrictions, W1-6)|
|  - OptimizationResultsPanel (Status, Baseline Comparison, Candidate Matrix, Breakdown) |
|  - OptimizationHistoryPanel (Traceable PostgreSQL Runs & Review Workflow)              |
+----------------------------------------------------------------------------------------+
                                           |
                    Bearer HS256 JWT (`frontend/src/services/api.js`)
                                           v
+----------------------------------------------------------------------------------------+
|                         FASTAPI OPTIMIZATION API LAYER                                 |
|  Router: `/api/v1/optimization` (`backend/app/api/v1/endpoints/optimization.py`)       |
|  - `GET/PUT /config`    - `POST /run`    - `GET /runs`    - `GET /runs/{uid}`          |
|  - `POST /runs/{uid}/review` (explicit RBAC: ADMIN, CONTROLLER, OPERATOR, AUDITOR)     |
+----------------------------------------------------------------------------------------+
                                           |
                                           v
+----------------------------------------------------------------------------------------+
|                    MODULAR OPTIMIZATION ENGINE (`modules/optimization/`)               |
|  1. `optimization_orchestrator.py`: Request/Dataset check, data loading, DB persistence|
|  2. `candidate_generator.py`      : Bounded horizon & midnight-crossing slot generator |
|  3. `impact_evaluator.py`         : Hard checks + train/block impact + normalized costs|
|  4. `objective_config.py`         : Centralized ObjectiveWeightsConfig & SolverLimits  |
|  5. `ortools_solver.py`           : ORToolsCpSatSolver(BaseOptimizationSolver)         |
|  6. `solver_service.py`           : DeterministicHeuristicSolver greedy fallback       |
|  7. `explanation_service.py`      : Structured factual rationales & baseline diff      |
+----------------------------------------------------------------------------------------+
                                           |
                                           v
+----------------------------------------------------------------------------------------+
|                       POSTGRESQL 18 PERSISTENCE (`alembic head 3d00024259e4`)          |
|  - `optimization_configurations`  - `optimization_runs`  - `optimization_candidates`   |
|  - Reads validated `scenarios`, `trains`, `track_sections`, `maintenance_blocks`,      |
|    `datasets` without ever mutating operational schedules automatically.               |
+----------------------------------------------------------------------------------------+
```

---

## 2. Separation of Concerns

- **Railway Domain Logic**: Lives in `ScenarioService`, `TrackSectionService`, `TimeService`, `MaintenanceService`, and `impact_evaluator.py` (interval overlap, priority delay heuristics, track section matching).
- **Mathematical Optimization Logic**: Isolated inside `ortools_solver.py` (`CpModel`, binary variables $x_{i,j}$, linear objective, pairwise exclusivity constraints) and `solver_interfaces.py`.
- **No Frontend Coupling**: The backend optimization engine depends strictly on canonical SQLAlchemy models and Pydantic schemas — zero UI or React Flow dependencies.
- **No Automatic Schedule Mutation**: Persisting optimization runs or recording `SELECTED_FOR_REVIEW` never modifies `trains` or `maintenance_blocks`.
