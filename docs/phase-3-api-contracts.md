# RailOpt AI — Phase 3 REST API Contracts Specification

**Document Version:** 1.0.0  
**Phase Target:** Phase 3 of 8 (Backend Integration, Timetable Persistence & Optimization Service)  
**Status:** Approved Architectural Contract  
**Base URL:** `/api/v1`

---

## 1. Overview and Design Principles

This document defines the formal REST API contracts for RailOpt AI Phase 3 backend integration. The endpoints establish the contract between the React frontend state machine (`ScenarioContext`, `trainService`, `maintenanceBlockService`, `schedulingPreviewService`) and the FastAPI / PostgreSQL backend.

### Key Principles:
1. **Idempotency and Determinism**: Evaluation endpoints (`/scheduling/evaluate` and `/scheduling/candidates`) are deterministic and side-effect free.
2. **Standard Error Schema**: All 4xx and 5xx responses conform to a unified error schema.
3. **Pydantic Validation**: All request bodies enforce strict typing, time format validation (`HH:MM`), and enum validation.
4. **Safety Disclaimer Requirement**: Any response returning scheduling recommendations or conflict analyses must include:  
   `"disclaimer": "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"`.

---

## 2. Standard Error Schema

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable description of error",
    "details": [
      {
        "field": "start_time",
        "issue": "Invalid time format. Expected 'HH:MM' in 24-hour range."
      }
    ],
    "timestamp": "2026-11-30T14:00:00Z"
  }
}
```

---

## 3. Endpoints Specification

### 3.1 Scenarios Management

#### `GET /api/v1/scenarios`
Retrieves all available timetable scenarios.
- **Response `200 OK`**:
```json
[
  {
    "id": "SCEN-01",
    "name": "Northern Corridor Peak Timetable",
    "description": "Dense mixed-traffic timetable across NDLS-GZB-CNB corridor.",
    "corridor": "Northern Corridor (NDLS - CNB)",
    "is_default": true,
    "train_count": 24,
    "created_at": "2026-11-01T08:00:00Z"
  }
]
```

#### `POST /api/v1/scenarios`
Creates a new timetable scenario.
- **Request Body**:
```json
{
  "name": "Weekend Monsoon Special Schedule",
  "description": "Reduced commuter services with extended civil engineering slots.",
  "corridor": "Northern Corridor (NDLS - CNB)",
  "trains": []
}
```
- **Response `201 Created`**: Returns full scenario object with generated `id`.

#### `POST /api/v1/scenarios/{id}/duplicate`
Clones an existing scenario including all train services.
- **Response `201 Created`**: Returns duplicate scenario with ID prefix `SCEN-COPY-`.

#### `DELETE /api/v1/scenarios/{id}`
Deletes a custom scenario. Baseline default scenarios return `400 Bad Request`.

---

### 3.2 Train Timetable Services

#### `GET /api/v1/scenarios/{scenario_id}/trains`
Retrieves trains for a given scenario with optional filtering and pagination.
- **Query Parameters**:
  - `search` (string, optional)
  - `category` (enum: `Express`, `Passenger`, `Freight`, `Special`, optional)
  - `direction` (enum: `UP`, `DN`, optional)
  - `priority` (enum: `High`, `Medium`, `Low`, optional)
  - `track_section` (string, optional)
  - `sort_by` (default: `departure_time`)
  - `sort_order` (default: `asc`)
- **Response `200 OK`**:
```json
{
  "scenario_id": "SCEN-01",
  "total": 24,
  "trains": [
    {
      "id": "t-12001",
      "train_number": "12001",
      "train_name": "Shatabdi Express",
      "category": "Express",
      "origin": "NDLS",
      "destination": "CNB",
      "priority": "High",
      "departure_time": "06:00",
      "arrival_time": "10:30",
      "track_section": "SEC-NDLS-GZB-UP",
      "direction": "UP",
      "status": "SCHEDULED"
    }
  ]
}
```

#### `POST /api/v1/scenarios/{scenario_id}/trains`
Adds a single train to a scenario. Validates uniqueness of `train_number`.

#### `POST /api/v1/scenarios/{scenario_id}/trains/bulk-import`
Imports an array of trains from CSV or JSON.
- **Request Body**:
```json
{
  "replace_existing": false,
  "trains": [
    {
      "train_number": "12423",
      "train_name": "Rajdhani Express",
      "category": "Express",
      "origin": "NDLS",
      "destination": "CNB",
      "priority": "High",
      "departure_time": "16:55",
      "arrival_time": "20:45",
      "track_section": "SEC-NDLS-GZB-UP",
      "direction": "UP"
    }
  ]
}
```
- **Response `200 OK`**: `{ "imported_count": 1, "total_trains": 25, "warnings": [] }`.

---

### 3.3 Track Section Topology

#### `GET /api/v1/track-sections`
Retrieves physical corridor topology and loop siding definitions.
- **Response `200 OK`**:
```json
[
  {
    "id": "SEC-NDLS-GZB-UP",
    "name": "New Delhi - Ghaziabad Up Main",
    "code": "NDLS-GZB-UP",
    "origin": "NDLS",
    "destination": "GZB",
    "direction": "UP",
    "length_km": 25.4,
    "speed_limit_kmph": 130,
    "has_ohe": true,
    "electrification_status": "25kV AC",
    "loop_lines_available": ["LOOP-GZB-01", "LOOP-GZB-02"],
    "max_axle_load_tonnes": 22.82
  }
]
```

---

### 3.4 Maintenance Blocks Management

#### `GET /api/v1/maintenance-blocks`
Retrieves all maintenance blocks (drafts, pending review, approved).

#### `POST /api/v1/maintenance-blocks`
Creates a maintenance draft.
- **Request Body**:
```json
{
  "title": "GZB Track Tamping & Alignment",
  "block_code": "BLK-NDLS-GZB-01",
  "track_section_id": "SEC-NDLS-GZB-UP",
  "direction": "UP",
  "maintenance_type": "Ballast Tamping",
  "start_time": "01:00",
  "end_time": "04:00",
  "requested_duration_minutes": 180,
  "priority": "High",
  "preferred_alternative": "LOOP-GZB-01",
  "description": "Scheduled deep ballast tamping on UP line",
  "notes": "Requires OHE power cutoff"
}
```

---

### 3.5 Scheduling Evaluation & Candidate Comparison

#### `POST /api/v1/scheduling/evaluate`
Performs interval overlap and conflict detection on a proposed block draft against a timetable.
- **Request Body**:
```json
{
  "scenario_id": "SCEN-01",
  "block_draft": {
    "track_section_id": "SEC-NDLS-GZB-UP",
    "direction": "UP",
    "start_time": "01:00",
    "end_time": "04:00",
    "requested_duration_minutes": 180,
    "priority": "High"
  }
}
```
- **Response `200 OK`**:
```json
{
  "status": "FEASIBLE_CANDIDATE",
  "feasibility_score": 94,
  "total_delay_minutes": 15,
  "impacted_trains": [
    {
      "train_number": "FR-801",
      "train_name": "Automobile Carrier",
      "category": "Freight",
      "priority": "Low",
      "departure_time": "01:30",
      "arrival_time": "05:30",
      "estimated_delay_minutes": 15,
      "regulation_action": "Loop Siding Regulation",
      "conflict_severity": "LOW"
    }
  ],
  "draft_collisions": [],
  "summary": "Feasible window: 1 low-priority freight service manageable via loop siding.",
  "disclaimer": "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"
}
```

#### `POST /api/v1/scheduling/candidates`
Generates and ranks Candidate Windows A, B, and C with mathematical scoring.
- **Response `200 OK`**: Returns candidate matrix with badges, rationales, and delay metrics.


### 3.6 Authentication & Profile

#### `POST /api/v1/auth/login`
Authenticates railway operations user and returns an HS256 JWT access token.
- **Request Body**:
```json
{
  "username": "controller_01",
  "password": "railopt123"
}
```
- **Response `200 OK`**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in_minutes": 480
}
```

#### `GET /api/v1/auth/me`
Retrieves currently authenticated user's profile and RBAC role.
- **Headers**: `Authorization: Bearer <token>`
- **Response `200 OK`**:
```json
{
  "id": 1,
  "username": "controller_01",
  "email": "controller.dli@railopt.local",
  "full_name": "Northern Corridor Section Controller 01",
  "role": "CONTROLLER",
  "is_active": true
}
```
