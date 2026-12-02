# RailOpt AI — Phase 3 Database Design & Relational Schema

**Document Version:** 1.0.0  
**Database Engine:** PostgreSQL 18.x  
**Port:** 5433  
**Database Name:** `railopt_db`  
**ORM:** SQLAlchemy 2.0  
**Migration Manager:** Alembic  
**Alembic Head:** `41386aef0901` (`002_railway_domain_models`)

---

## 1. Schema Overview

The relational database architecture models the complete railway physical topology, operational timetable scenarios, maintenance work possessions, and decision-support evaluation outputs.

```
+-----------------------------------------------------------------------------------------+
|                                    CORRIDORS & TOPOLOGY                                 |
+-----------------------------------------------------------------------------------------+
| corridors                                                                               |
|   id (PK, int)                                                                          |
|   code (UQ, varchar 50) e.g. 'NDLS-CNB'                                                 |
|   name (varchar 128)                                                                    |
|   description (varchar 255)                                                             |
|   is_active (boolean)                                                                   |
+-----------------------------------------------------------------------------------------+
           | 1
           |
           | N
+-----------------------------------------------------------------------------------------+
| track_sections                                                                          |
|   id (PK, int)                                                                          |
|   corridor_id (FK -> corridors.id)                                                      |
|   section_code (UQ, varchar 64) e.g. 'SEC-NDLS-GZB-UP'                                  |
|   start_station_id (FK -> stations.id)                                                  |
|   end_station_id (FK -> stations.id)                                                    |
|   line_type (varchar 32) e.g. 'DOUBLE', 'QUAD'                                          |
|   electrification_type (varchar 32) e.g. '25kV AC'                                      |
|   speed_limit_kmh (int)                                                                 |
|   loop_capacity (int)                                                                   |
+-----------------------------------------------------------------------------------------+

+-----------------------------------------------------------------------------------------+
|                                  TIMETABLE SCENARIOS & TRAINS                           |
+-----------------------------------------------------------------------------------------+
| scenarios                                                                               |
|   id (PK, int)                                                                          |
|   scenario_id (UQ, varchar 64) e.g. 'SCEN-01'                                           |
|   name (varchar 128)                                                                    |
|   description (varchar 500)                                                             |
|   corridor_name (varchar 128)                                                           |
|   is_default (boolean)                                                                  |
|   is_custom (boolean)                                                                   |
|   created_at, updated_at (timestamptz)                                                  |
+-----------------------------------------------------------------------------------------+
           | 1
           |
           | N (ondelete="CASCADE")
+-----------------------------------------------------------------------------------------+
| trains                                                                                  |
|   id (PK, int)                                                                          |
|   train_id (varchar 64, not null) e.g. 't-12001'                                        |
|   scenario_id (FK -> scenarios.id, int, index)                                          |
|   train_number (varchar 32, not null) e.g. '12001'                                      |
|   train_name (varchar 128)                                                              |
|   category (varchar 32) e.g. 'Express', 'Passenger', 'Freight'                          |
|   origin (varchar 64)                                                                   |
|   destination (varchar 64)                                                              |
|   priority (varchar 32) e.g. 'High', 'Medium', 'Low'                                    |
|   departure_time (varchar 8) e.g. '06:00'                                               |
|   arrival_time (varchar 8) e.g. '10:30'                                                 |
|   track_section (varchar 64)                                                            |
|   direction (varchar 8) e.g. 'UP', 'DN'                                                 |
|   status (varchar 32) e.g. 'SCHEDULED'                                                  |
|   CONSTRAINT uq_scenario_train_number UNIQUE (scenario_id, train_number)                |
+-----------------------------------------------------------------------------------------+

+-----------------------------------------------------------------------------------------+
|                              MAINTENANCE POSSESSIONS & EVALUATIONS                      |
+-----------------------------------------------------------------------------------------+
| maintenance_blocks                                                                      |
|   id (PK, int)                                                                          |
|   block_code (UQ, varchar 64) e.g. 'BLK-NDLS-GZB-01'                                    |
|   title (varchar 128)                                                                   |
|   corridor_name (varchar 128)                                                           |
|   track_section_id (varchar 64)                                                         |
|   direction (varchar 16)                                                                |
|   maintenance_type (varchar 64)                                                         |
|   start_time (varchar 8)                                                                |
|   end_time (varchar 8)                                                                  |
|   requested_duration_minutes (int)                                                      |
|   priority (varchar 32)                                                                 |
|   preferred_alternative (varchar 64)                                                    |
|   status (varchar 32) e.g. 'DRAFT', 'REQUIRES_REVIEW', 'FEASIBLE_CANDIDATE'             |
|   description, notes (text)                                                             |
+-----------------------------------------------------------------------------------------+
           | 1
           |
           | N
+-----------------------------------------------------------------------------------------+
| scheduling_evaluations                                                                  |
|   id (PK, int)                                                                          |
|   evaluation_id (UQ, varchar 64)                                                        |
|   maintenance_block_id (FK -> maintenance_blocks.id)                                    |
|   scenario_id (FK -> scenarios.id)                                                      |
|   status (varchar 32)                                                                   |
|   feasibility_score (int)                                                               |
|   total_delay_minutes (int)                                                             |
|   impacted_trains_data (JSON)                                                           |
|   draft_collisions_data (JSON)                                                          |
|   summary (text)                                                                        |
|   safety_disclaimer (varchar 255)                                                       |
+-----------------------------------------------------------------------------------------+
           | 1
           |
           | N
+-----------------------------------------------------------------------------------------+
| candidate_windows                                                                       |
|   id (PK, int)                                                                          |
|   evaluation_id (FK -> scheduling_evaluations.id)                                       |
|   candidate_code (varchar 32) e.g. 'CANDIDATE-A', 'CANDIDATE-B'                         |
|   name (varchar 128)                                                                    |
|   start_time (varchar 8), end_time (varchar 8)                                          |
|   duration_minutes (int)                                                                |
|   feasibility_score (int), total_delay_minutes (int)                                    |
|   badge (varchar 64), rationale (text)                                                  |
|   is_best_choice (boolean)                                                              |
+-----------------------------------------------------------------------------------------+

+-----------------------------------------------------------------------------------------+
|                                    USERS & ACCESS CONTROL                               |
+-----------------------------------------------------------------------------------------+
| roles                                                                                   |
|   id (PK, int)                                                                          |
|   name (UQ, varchar 50) e.g. 'CONTROLLER', 'OPERATOR', 'AUDITOR', 'ADMIN'               |
|   description (varchar 255)                                                             |
+-----------------------------------------------------------------------------------------+
           | 1
           |
           | N
+-----------------------------------------------------------------------------------------+
| users                                                                                   |
|   id (PK, int)                                                                          |
|   username (UQ, varchar 64) e.g. 'controller_01'                                        |
|   email (UQ, varchar 128)                                                               |
|   hashed_password (varchar 255)                                                         |
|   full_name (varchar 128)                                                               |
|   role_id (FK -> roles.id)                                                              |
|   is_active (boolean, server_default=true)                                              |
|   is_superuser (boolean, server_default=false)                                          |
+-----------------------------------------------------------------------------------------+
```

---

## 2. Alembic Migrations

1. `001_initial_phase1_models.py`:
   - Creates `roles`, `users`, `stations`, `track_sections`, `data_sources`, `audit_logs`.
   - Boolean defaults configured with native `sa.true()` / `sa.false()` for PostgreSQL 18 compatibility.
2. `20261130_2103_41386aef0901_002_railway_domain_models.py`:
   - Creates `corridors`, `scenarios`, `trains`, `maintenance_categories`, `maintenance_blocks`, `scheduling_evaluations`, `candidate_windows`.
   - Enforces unique constraint `uq_scenario_train_number` on `[scenario_id, train_number]`.
   - Configures foreign keys with cascading delete on scenario removal.

---

## 3. Database Health and Verification

Live PostgreSQL 18 connection verification via psycopg2:
```python
conn = psycopg2.connect('postgresql://railopt_user:railopt_password@127.0.0.1:5433/railopt_db')
# Result: 14 public tables active; Alembic migration head applied.
```
All tables verified by automated integration tests in `backend/tests/test_postgres_integration.py`.
