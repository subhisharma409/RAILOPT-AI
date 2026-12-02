# RailOpt AI — Phase 3 REST API Implementation Report

**Document Version:** 1.0.0  
**Phase Target:** Phase 3 of 8  
**Verification Date:** 2026-11-30  
**Status:** FULLY IMPLEMENTED & VERIFIED  

---

## 1. Summary of Registered Routers

All endpoints are composed under the `/api/v1` prefix in `backend/app/api/v1/api.py`:

| Endpoint Prefix | Tag | Description | Router File |
| :--- | :--- | :--- | :--- |
| `/health` | Health | Service liveness, readiness, PostgreSQL connectivity | `endpoints/health.py` |
| `/system` | System | Runtime metadata and non-operational safety disclaimer | `endpoints/system.py` |
| `/auth` | Authentication | Controller login, HS256 JWT generation, profile check | `endpoints/auth.py` |
| `/scenarios` | Scenarios | Timetable scenarios CRUD, cloning, and baseline reset | `endpoints/scenarios.py` |
| `/trains` | Trains | Train CRUD, corridor filtering, and bulk batch import | `endpoints/trains.py` |
| `/track-sections` | Track Sections | Corridor section topology and stations list | `endpoints/track_sections.py` |
| `/maintenance-blocks` | Maintenance Blocks | Maintenance possession drafts CRUD & state management | `endpoints/maintenance.py` |
| `/scheduling` | Scheduling Evaluation | Conflict simulation and 3-alternative window ranking | `endpoints/scheduling.py` |

---

## 2. Implemented Endpoint Specifications

### 2.1 Authentication & Profile
- `POST /api/v1/auth/login`
  - Input: `{"username": "controller_01", "password": "..."}`
  - Output: `{"access_token": "...", "token_type": "bearer", "expires_in_minutes": 480}`
  - Verified: Correct credentials return valid token; invalid credentials return HTTP 401.
- `GET /api/v1/auth/me`
  - Headers: `Authorization: Bearer <token>`
  - Output: `{"id": 1, "username": "controller_01", "role": "CONTROLLER", "is_active": true}`

### 2.2 Scenarios Management
- `GET /api/v1/scenarios`: Returns list of scenarios with calculated train counts.
- `POST /api/v1/scenarios`: Creates custom scenario. Returns HTTP 201 Created.
- `GET /api/v1/scenarios/{id}`: Returns scenario detail with embedded train array.
- `PUT /api/v1/scenarios/{id}`: Updates scenario metadata.
- `DELETE /api/v1/scenarios/{id}`: Deletes scenario and cascades deletion to associated trains. Returns HTTP 204 No Content.
- `POST /api/v1/scenarios/{id}/duplicate`: Deep clones scenario and all assigned trains. Returns HTTP 201 Created.
- `POST /api/v1/scenarios/reset/defaults`: Resets scenarios to standard Northern Corridor baselines (`SCEN-01`, `SCEN-02`, `SCEN-03`).

### 2.3 Trains Management
- `GET /api/v1/trains`: Supports query params `scenario_id`, `category`, `direction`, `search`.
- `POST /api/v1/trains`: Creates train with unique check on `(scenario_id, train_number)`.
- `GET /api/v1/trains/{id}`: Retrieves train details.
- `PUT /api/v1/trains/{id}`: Modifies timetable timings, priority, or track section.
- `DELETE /api/v1/trains/{id}`: Deletes train. Returns HTTP 204 No Content.
- `POST /api/v1/trains/bulk-import`: Imports batch array of trains with duplicate avoidance.

### 2.4 Maintenance Blocks
- `GET /api/v1/maintenance-blocks`: Retrieves drafts with status and section filters.
- `POST /api/v1/maintenance-blocks`: Creates maintenance draft with 24h `HH:MM` time validation.
- `GET /api/v1/maintenance-blocks/{id}`: Retrieves draft specification.
- `PUT /api/v1/maintenance-blocks/{id}`: Updates draft parameters or notes.
- `DELETE /api/v1/maintenance-blocks/{id}`: Removes draft. Returns HTTP 204 No Content.
- `POST /api/v1/maintenance-blocks/reset/defaults`: Restores default drafts (`BLK-NDLS-GZB-01`, `BLK-GZB-CNB-02`).

### 2.5 Scheduling Evaluation & Candidate Generation
- `POST /api/v1/scheduling/evaluate`
  - Evaluates possession draft against corridor trains.
  - Returns status (`FEASIBLE_CANDIDATE`, `CONFLICT_DETECTED`, `REQUIRES_REVIEW`), feasibility score (0–100), total delay minutes, impacted trains list, and mandatory disclaimer.
- `POST /api/v1/scheduling/candidates`
  - Generates 3 ranked alternative windows (Requested slot, Nocturnal window, Midday window) with feasibility scores and badges.
  - Mandatory disclaimer attached to all responses.

---

## 3. Verification Summary

Every endpoint was tested against live PostgreSQL 18 with automated pytest cases in `backend/tests/` and Vitest tests in `frontend/src/test/`. All 38 backend tests and 54 frontend tests passed.
