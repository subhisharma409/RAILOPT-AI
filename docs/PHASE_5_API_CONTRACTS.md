# RailOpt AI — Phase 5 Optimization REST API Contracts

**Document Version:** 1.0.0  
**Base Prefix:** `/api/v1/optimization`  
**Authentication:** Strict Bearer HS256 JWT required on all endpoints.  

---

## 1. Optimization Endpoints

| Method | Path | Allowed Roles | Description | Response |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/optimization/config` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Retrieves active default objective weights (`w1..w6`) & execution limits | `200 OK` (`OptimizationConfigResponse`) |
| `PUT` | `/api/v1/optimization/config` | ADMIN | Updates global default weights & execution bounds (audited) | `200 OK` (`OptimizationConfigResponse`) |
| `POST` | `/api/v1/optimization/run` | ADMIN, CONTROLLER, OPERATOR | Validates scenario/dataset, runs CP-SAT or Heuristic solver, persists run & candidates | `201 Created` / `400 Bad Request` |
| `GET` | `/api/v1/optimization/runs` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Lists historical optimization runs (paginated, filterable by `scenario_code`) | `200 OK` (`List[OptimizationRunSummaryResponse]`) |
| `GET` | `/api/v1/optimization/runs/{run_uid}` | ADMIN, CONTROLLER, OPERATOR, AUDITOR | Retrieves full run detail, baseline comparison, candidates, constraints, and explanations | `200 OK` / `404 Not Found` |
| `POST` | `/api/v1/optimization/runs/{run_uid}/review` | CONTROLLER, ADMIN | Records controller review decision (`SELECTED_FOR_REVIEW` / `DISMISSED`) without modifying live schedules | `200 OK` / `422 Unprocessable Entity` |

---

## 2. Mandatory Safety Disclaimer

Every `OptimizationRunDetailResponse` payload explicitly returns:
```json
"safety_disclaimer": "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"
```
