# RailOpt AI — Phase 5 Security & RBAC Audit Report

**Document Version:** 1.0.0  
**Date:** 2026-12-02  
**Status:** PASS  

---

## 1. Phase 5 RBAC Permission Matrix

Enforced server-side using `require_roles(*allowed_roles)` (`backend/app/services/auth_service.py`):

| Operation | Unauthenticated | `AUDITOR` | `OPERATOR` | `CONTROLLER` | `ADMIN` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET /api/v1/optimization/config` & `/runs` | `401` | `200` | `200` | `200` | `200` |
| `POST /api/v1/optimization/run` | `401` | `403` | `201` | `201` | `201` |
| `POST /api/v1/optimization/runs/{uid}/review` | `401` | `403` | `403` | `200` | `200` |
| `PUT /api/v1/optimization/config` | `401` | `403` | `403` | `403` | `200` |

---

## 2. Security Controls Verified

1. **Bounded Solver Execution**: Request schema limits (`max_tasks <= 10`, `max_candidates <= 48`, `time_limit_seconds <= 30.0`) prevent DoS via unbounded optimization loops.
2. **Dataset Integrity Gate**: Rejects optimization requests referencing `VALIDATION_FAILED` or `REJECTED` Phase 4 datasets (`400 Bad Request`).
3. **Audit Logging**: `OPTIMIZATION_RUN_EXECUTED`, `OPTIMIZATION_CANDIDATE_REVIEWED`, and `OPTIMIZATION_CONFIG_UPDATED` write persistent entries into `audit_logs`.
4. **No Stack Trace Exposure**: Centralized exception handler and safe solver try/except prevent internal stack traces or credentials from leaking in API responses.
5. **Secret Scan (`python scripts/secret_scan.py`)**: `SUCCESS: 0 real credentials detected in tracked files.`
