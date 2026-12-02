# RailOpt AI — Phase 4 Automated Test Report

**Document Version:** 1.0.0  
**Date:** 2026-12-02  
**Total Automated Tests:** **106** (`47` Backend Pytest + `59` Frontend Vitest)  
**Passing:** **106 / 106 (100%)**  

---

## 1. Backend Test Suite (`python -m pytest backend/tests -v`)

- **Result:** `47 passed, 8 warnings in 10.11s` (exit code `0`)
- **Database Coverage:**
  - `test_postgres_integration.py` (6/6 PASSED against live PostgreSQL 18.4 on port `5433`):
    - Verified PostgreSQL 18 connection, all 17 public tables (including `data_sources`, `datasets`, `dataset_validation_issues`, `dataset_import_history`), Alembic head `14e14f09a95a`, transactional persistence, unique constraint enforcement, and `ON DELETE CASCADE` on `datasets`.
  - `test_phase4_ingestion.py` (5/5 PASSED):
    - `test_csv_ingestion_end_to_end_and_scheduling_integration`: Verified CSV upload $\rightarrow$ alias mapping $\rightarrow$ normalization $\rightarrow$ validation $\rightarrow$ quality scoring (`100.0`) $\rightarrow$ approve $\rightarrow$ `CREATE_NEW_SCENARIO` import $\rightarrow$ live scheduling evaluation on imported scenario.
    - `test_json_ingestion_merge_and_duplicate_fingerprint_guard`: Verified JSON scenario bundle upload, duplicate SHA-256 + version `409 Conflict` guard, version increment `1.1`, and `IMPORT_INTO_SCENARIO`.
    - `test_invalid_dataset_blocks_approval_and_computes_quality_metrics`: Verified error detection (`STRUCT-TRN-03`, `DOM-TRN-03`, `REF-TRN-06`, `DOM-TRN-01`), blocking `422` on `/approve`, and `/reject` audit trail.
    - `test_transactional_rollback_on_conflict_strategy`: Verified `REJECT_CONFLICTS` savepoint rollback leaves zero partial records in `SCEN-01` and records `ROLLBACK` entry in history.
    - `test_stations_and_maintenance_blocks_ingestion`: Verified `STATIONS` and `MAINTENANCE_BLOCKS` ingestion into `/track-sections/stations/all` and `/maintenance-blocks`.
  - `test_phase4_security_rbac.py` (3/3 PASSED):
    - Verified `401` unauthenticated rejection, explicit `ADMIN`/`CONTROLLER`/`OPERATOR`/`AUDITOR` matrix (`403` vs `200/201/204`), and malicious filename/extension/empty/binary/oversized (`>5 MB`) upload rejection (`400`).
  - Phase 1–3 Regression Tests (33/33 PASSED): Auth, Health, System, Models, Scenarios, Trains, Maintenance, Scheduling, Optimization Solver.

---

## 2. Frontend Test Suite (`npm --prefix frontend test -- --run`)

- **Result:** `Test Files 9 passed (9) | Tests 59 passed (59) in 15.86s` (exit code `0`)
- **Phase 4 Tests (`frontend/src/test/datasets.test.jsx` — 4/4 PASSED):**
  - Explicit offline warning when backend/PostgreSQL unreachable.
  - Controller authentication, datasets & data sources listing, approve & import persistence flow, preview/mapping tab, 5-dimension validation & quality breakdown, and ingestion history rendering.
  - `AUDITOR` read-only permission badges (`Upload: DENIED`, `Approve/Import: DENIED`).
  - Client-side invalid extension rejection (`.exe`).
- **Route Verification (`frontend/src/test/routes.test.jsx` — 10/10 PASSED):**
  - Verified all 10 routes including `/datasets` (`Railway Data Ingestion & Quality Hub`).
- **Phase 2–3 Regression Suites (45/45 PASSED):** `scheduling.test.jsx`, `timetable.test.jsx`, `api.test.jsx`, `scenario.test.jsx`, `components.test.jsx`, `navigation.test.jsx`, `dashboardIntegration.test.jsx`.

---

## 3. Frontend Production Build (`npm --prefix frontend run build`)

- **Result:** `✓ built in 8.71s` (`2219 modules transformed`, `0` errors)
- Code-split chunk generated for Phase 4 route: `dist/assets/Datasets-B...js` (`43.05 kB`, gzip `10.80 kB`), main index bundle `221.46 kB` (`68.72 kB` gzip).

---

## 4. Live Full-Stack HTTP + PostgreSQL Smoke Verification

Executed directly against running FastAPI (`127.0.0.1:8000`) + PostgreSQL 18 (`127.0.0.1:5433`):
- `GET /api/v1/health/ready` $\rightarrow$ `200 OK`, `{'connected': True, 'dialect': 'postgresql'}`
- `POST /api/v1/datasets/upload` (`live_phase4_demo.csv`) $\rightarrow$ `201 Created`, `DS-20261202160117-30A414`, `AWAITING_REVIEW`, `Score: 100.0`
- `POST /api/v1/datasets/DS-20261202160117-30A414/approve` $\rightarrow$ `200 OK`, `APPROVED`
- `POST /api/v1/datasets/DS-20261202160117-30A414/import` (`CREATE_NEW_SCENARIO`) $\rightarrow$ `200 OK`, `IMPORTED`, `target_scenario_id: SCEN-ING-771870`, `imported_record_count: 2`
