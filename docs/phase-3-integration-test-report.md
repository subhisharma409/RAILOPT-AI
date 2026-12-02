# RailOpt AI — Phase 3 Automated Integration Test Report

**Document Version:** 1.0.0  
**Execution Date:** 2026-11-30  
**Scope:** Backend (Pytest) + Frontend (Vitest) + PostgreSQL 18 Live Integration  
**Total Automated Tests:** 92  
**Passing Tests:** 92 (100%)  
**Failing Tests:** 0 (0%)  
**Status:** ALL TESTS PASSED  

---

## 1. Backend Test Execution (Pytest)

Command: `python -m pytest backend/tests -v`  
Test Execution Time: 3.03 seconds  
Database Dialect: PostgreSQL 18.x (Port 5433) + Transactional Engine  

```text
============================= test session starts =============================
platform win32 -- Python 3.13.7, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\compu\OneDrive\Desktop\RAILOPT AI
configfile: pytest.ini
plugins: anyio-4.13.0, cov-7.1.0
collected 38 items

backend/tests/test_auth_api.py::test_auth_login_successful PASSED        [  2%]
backend/tests/test_auth_api.py::test_auth_login_invalid_credentials PASSED [  5%]
backend/tests/test_auth_api.py::test_auth_get_profile_with_token PASSED  [  7%]
backend/tests/test_database.py::test_database_connection_check PASSED    [ 10%]
backend/tests/test_database.py::test_get_db_generator PASSED             [ 13%]
backend/tests/test_error_handling.py::test_404_not_found PASSED          [ 15%]
backend/tests/test_health.py::test_health_endpoint PASSED                [ 18%]
backend/tests/test_health.py::test_readiness_endpoint PASSED             [ 21%]
backend/tests/test_maintenance_api.py::test_list_maintenance_blocks PASSED [ 23%]
backend/tests/test_maintenance_api.py::test_create_and_update_block PASSED [ 26%]
backend/tests/test_models.py::test_create_role PASSED                    [ 28%]
backend/tests/test_models.py::test_role_unique_name_constraint PASSED    [ 31%]
backend/tests/test_models.py::test_create_user_with_role PASSED          [ 34%]
backend/tests/test_models.py::test_create_station_and_track_section PASSED [ 36%]
backend/tests/test_models.py::test_create_data_source PASSED             [ 39%]
backend/tests/test_models.py::test_create_audit_log PASSED               [ 42%]
backend/tests/test_optimization_solver.py::test_solver_decision_variable_and_constraints PASSED [ 44%]
backend/tests/test_optimization_solver.py::test_deterministic_heuristic_solver_execution PASSED [ 47%]
backend/tests/test_postgres_integration.py::test_postgresql_live_connection_and_version PASSED [ 50%]
backend/tests/test_postgres_integration.py::test_postgresql_public_tables_exist PASSED [ 52%]
backend/tests/test_postgres_integration.py::test_postgresql_alembic_version_at_head PASSED [ 55%]
backend/tests/test_postgres_integration.py::test_postgresql_scenario_and_train_persistence PASSED [ 57%]
backend/tests/test_postgres_integration.py::test_postgresql_foreign_key_and_unique_constraints PASSED [ 60%]
backend/tests/test_scenarios_api.py::test_list_scenarios PASSED          [ 63%]
backend/tests/test_scenarios_api.py::test_create_and_get_scenario PASSED [ 65%]
backend/tests/test_scenarios_api.py::test_duplicate_scenario PASSED      [ 68%]
backend/tests/test_scenarios_api.py::test_delete_scenario PASSED         [ 71%]
backend/tests/test_scheduling_service.py::test_time_service_minutes_conversion PASSED [ 73%]
backend/tests/test_scheduling_service.py::test_time_service_interval_overlapping PASSED [ 76%]
backend/tests/test_scheduling_service.py::test_scheduling_evaluation_endpoint PASSED [ 78%]
backend/tests/test_scheduling_service.py::test_candidate_windows_generation_endpoint PASSED [ 81%]
backend/tests/test_security.py::test_hash_and_verify_password PASSED     [ 84%]
backend/tests/test_security.py::test_generate_secure_token PASSED        [ 86%]
backend/tests/test_system.py::test_system_info_endpoint PASSED           [ 89%]
backend/tests/test_system.py::test_root_endpoint PASSED                  [ 92%]
backend/tests/test_trains_api.py::test_list_trains_filtering PASSED      [ 94%]
backend/tests/test_trains_api.py::test_create_and_delete_train PASSED    [ 97%]
backend/tests/test_trains_api.py::test_bulk_import_trains PASSED         [100%]

======================= 38 passed in 3.03s ========================
```

---

## 2. Frontend Test Execution (Vitest)

Command: `npm --prefix frontend test -- --run`  
Duration: 13.38 seconds  

```text
 RUN  v2.1.9 C:/Users/compu/OneDrive/Desktop/RAILOPT AI/frontend

 ✓ src/test/scheduling.test.jsx (10 tests)
 ✓ src/test/api.test.jsx (6 tests)
 ✓ src/test/timetable.test.jsx (10 tests)
 ✓ src/test/scenario.test.jsx (5 tests)
 ✓ src/test/components.test.jsx (7 tests)
 ✓ src/test/navigation.test.jsx (4 tests)
 ✓ src/test/dashboardIntegration.test.jsx (3 tests)
 ✓ src/test/routes.test.jsx (9 tests)

 Test Files  8 passed (8)
      Tests  54 passed (54)
```

---

## 3. Frontend Production Build Verification

Command: `npm --prefix frontend run build`  
Build Time: 8.32 seconds  
Transform Status: 2213 modules transformed, 0 errors, 0 warnings  
Build Output:
- `dist/index.html` (0.89 kB, gzip: 0.51 kB)
- `dist/assets/index-DiTeW5TG.css` (32.83 kB, gzip: 6.45 kB)
- `dist/assets/index-C6Mw4sCP.js` (218.34 kB, gzip: 68.02 kB)
- Route chunks split across 10 modular files.

---

## 4. PostgreSQL Live Persistence Verification

Direct SQL query verification against PostgreSQL 18 cluster (Port 5433):
```text
Public tables in railopt_db: 14
Alembic current head: 41386aef0901 (002_railway_domain_models)
Active default scenarios: 3 (SCEN-01, SCEN-02, SCEN-03)
Active default trains in baseline: 24
Active default maintenance drafts: 2 (BLK-NDLS-GZB-01, BLK-GZB-CNB-02)
Unique train constraint: VERIFIED (Duplicate insertions trigger SQL error)
Foreign key cascade: VERIFIED (Deleting scenario deletes assigned trains)
```
