# RailOpt AI — Phase 3 System Architecture

**Document Version:** 1.0.0  
**Phase Target:** Phase 3 of 8 (Backend Integration, Timetable Persistence, Railway Domain Data Models & Optimization Solver Foundations)  
**Execution Date:** 2026-11-30  
**Status:** IMPLEMENTED & VERIFIED  

---

## 1. Executive Architecture Summary

RailOpt AI Phase 3 establishes the end-to-end full-stack integration between the React 18 interactive frontend and the Python / FastAPI / PostgreSQL 18 backend.

The platform architecture transitions from client-side simulation into an authoritative client-server architecture with persistent railway data models, bidirectional synchronization, zero-dependency token authentication, and modular optimization solver foundations.

```
+---------------------------------------------------------------------------------------+
|                                    PRESENTATION LAYER                                 |
|  React 18 + Vite SPA | Tailwind CSS Industrial Theme | Lucide React | Recharts        |
|  - Section Controller Workspace (/controller)                                        |
|  - Operations Dashboard (/operations)  - Passenger Portal (/passengers)               |
|  - AI Optimization Hub (/optimization) - Disruption Heatmaps (/analytics)             |
+---------------------------------------------------------------------------------------+
                                          |
                    Bidirectional API Client (`services/api.js`)
                    Optimistic State Cache (`ScenarioContext.jsx`)
                                          v
+---------------------------------------------------------------------------------------+
|                                  API GATEWAY / ROUTING                                |
|  FastAPI v0.115+ Application (`backend/app/main.py`)                                  |
|  CORS Middleware | Centralized Exception Handling | HS256 JWT Dependency Check        |
|  - /api/v1/health & /ready              - /api/v1/auth (/login, /me)                  |
|  - /api/v1/scenarios                    - /api/v1/trains (CRUD, bulk import)          |
|  - /api/v1/track-sections & stations    - /api/v1/maintenance-blocks                 |
|  - /api/v1/scheduling (/evaluate, /candidates)                                        |
+---------------------------------------------------------------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------+
|                                BUSINESS SERVICES LAYER                                |
|  - ScenarioService: Scenario lifecycle, baseline seeding, deep duplication            |
|  - TrainService: Train CRUD, timetable conflict detection, bulk batch import          |
|  - TrackSectionService: Corridor topology, electrification, loop line siding tracking |
|  - MaintenanceService: Possession drafts lifecycle, status state transitions          |
|  - TimeService: HH:MM arithmetic, overnight interval wrapping [22:00 -> 04:00)        |
|  - SchedulingService: Authoritative conflict simulation & penalty estimation          |
|  - AuthService: PBKDF2 hashing, zero-dependency HS256 JWT encoding/decoding          |
+---------------------------------------------------------------------------------------+
                      |                                            |
                      v                                            v
+------------------------------------+    +---------------------------------------------+
|    OPTIMIZATION FOUNDATIONS        |    |              DATA ACCESS LAYER              |
|  `BaseOptimizationSolver`          |    |  SQLAlchemy 2.0 ORM + Psycopg2 Pool         |
|  Decision Variables (Binary/Int)   |    |  Alembic Migration Versioning (001 -> 002)  |
|  Hard Constraints (HC-01, HC-02)   |    |  PostgreSQL 18 Cluster (Port 5433)          |
|  Soft Constraints (Weights/Cost)   |    |  Tables: corridors, scenarios, trains,      |
|  DeterministicHeuristicSolver      |    |  maintenance_blocks, scheduling_evaluations |
+------------------------------------+    +---------------------------------------------+
```

---

## 2. Core Subsystems

### 2.1 Authoritative Scheduling & Conflict Simulation
The backend `SchedulingService` performs definitive conflict analysis between scheduled train movements and proposed maintenance block draft windows:
1. **Interval Overlap**: Resolves both same-day intervals $[start, end)$ and overnight wrapping intervals $[start, 1440) \cup [0, end)$.
2. **Track Section Matching**: Identifies all active train services utilizing the specific track segment (`SEC-NDLS-GZB-UP`, `SEC-NDLS-GZB-DN`, etc.) in the target direction.
3. **Delay Penalty Formulation**:
   - High-Priority Express (Rajdhani, Shatabdi, Vande Bharat): 50.0 penalty weight per conflict.
   - Medium-Priority Commuter/MEMU: 25.0 penalty weight per conflict.
   - Low-Priority Freight: 10.0 penalty weight per conflict.
4. **Feasibility Scoring**:
   $$\text{Feasibility Score} = \max\left(0, \min\left(100, 100 - \sum \text{penalties}\right)\right)$$
5. **Candidate Window Generator**: Automatically derives three alternative ranked windows:
   - **Candidate A**: Exact requested possession window.
   - **Candidate B**: Optimal nocturnal low-density window (01:00 – 04:30).
   - **Candidate C**: Midday buffer window (11:30 – 14:30).

### 2.2 Optimization Foundations & Modular Interface
To prepare for future mixed-integer linear programming (MIP) and Google OR-Tools solvers:
- `BaseOptimizationSolver`: Abstract base interface enforcing `define_variables()`, `evaluate_constraints()`, and `solve()`.
- `DeterministicHeuristicSolver`: Phase 3 baseline implementation returning `SolverResultSchema`.
- Full separation of concerns ensuring future solver replacement requires zero changes to API contracts or database models.

### 2.3 Frontend Resilience & Optimistic Updates
The React `ScenarioContext` implements an optimistic update pattern with dual-layer storage:
- **Instant UI Response**: Local state is updated immediately upon user action.
- **Background Persistence**: Asynchronous requests synchronize changes to PostgreSQL via `services/api.js`.
- **Fault-Tolerant Fallback**: If backend network connectivity is interrupted, the frontend automatically falls back to local storage and cached simulation state without crashing or disrupting the controller workspace.

---

## 3. Strict Safety Boundary

All evaluation endpoints, solver outputs, and UI headers enforce the mandatory non-operational notice:
> **SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION**
RailOpt AI is strictly a decision-support prototype. It has no physical or electrical connection to railway interlocking, track circuit relays, or live signaling equipment.
