# RailOpt AI — Phase 4 Database Design & Migrations

**Document Version:** 1.0.0  
**Database Engine:** PostgreSQL 18.4 (Port `5433`, Database `railopt_db`)  
**Alembic Head Revision:** `14e14f09a95a` (`003_phase4_ingestion_models`)  

---

## 1. Migration Progression

| Revision | Parent | Description | Status |
| :--- | :--- | :--- | :--- |
| `001_initial_models` | *base* | Phase 1: `roles`, `users`, `stations`, `track_sections`, `data_sources`, `audit_logs` | Applied |
| `41386aef0901` | `001_initial_models` | Phase 3: `corridors`, `scenarios`, `trains`, `maintenance_categories`, `maintenance_blocks`, `scheduling_evaluations`, `candidate_windows` | Applied |
| `14e14f09a95a` | `41386aef0901` | **Phase 4**: Extended `data_sources`, created `datasets`, `dataset_validation_issues`, `dataset_import_history` | **Applied (Head)** |

Previous applied migrations (`001`, `002`) were preserved untouched; all Phase 4 schema changes were implemented strictly as forward migration `003_phase4_ingestion_models` with a named foreign key (`fk_data_sources_created_by_id_users`) supporting clean rollback.

---

## 2. Phase 4 Schema Extensions

### 2.1 Extended `data_sources` Table
Added columns with safe backward-compatible server defaults:
- `dataset_category` (`VARCHAR(64)`, default `'TRAIN_TIMETABLE'`)
- `file_format` (`VARCHAR(16)`, nullable)
- `record_count` (`INTEGER`, default `0`)
- `ingestion_status` (`VARCHAR(32)`, default `'REGISTERED'`)
- `source_provenance` (`VARCHAR(255)`, nullable)
- `created_by_id` (`INTEGER`, FK $\rightarrow$ `users.id`, indexed)

### 2.2 `datasets` Table
Stores dataset metadata, file provenance, SHA-256 fingerprint, ingestion lifecycle state (`UPLOADED`, `PROCESSING`, `VALIDATION_FAILED`, `AWAITING_REVIEW`, `APPROVED`, `REJECTED`, `IMPORTED`, `FAILED`), record counts (`record_count`, `valid_record_count`, `invalid_record_count`, `warning_record_count`, `duplicate_record_count`), quality metrics (`quality_score`, `quality_breakdown_json`), detected columns/mappings, preview/normalized records, review metadata (`uploaded_by_id`, `reviewed_by_id`, `rejection_reason`), and timestamps.

### 2.3 `dataset_validation_issues` Table
Stores granular validation issues linked via `dataset_id` (`FK -> datasets.id ON DELETE CASCADE`):
- `rule_id`, `category`, `severity`, `row_number`, `record_identifier`, `field_name`, `raw_value`, `message`, `suggested_correction`, `created_at`.

### 2.4 `dataset_import_history` Table
Immutable provenance & job execution log linked via `dataset_id` (`FK -> datasets.id ON DELETE CASCADE`):
- `job_uid` (Unique), `action` (`UPLOAD`, `VALIDATE`, `APPROVE`, `REJECT`, `IMPORT`, `ROLLBACK`), `status` (`SUCCESS`, `FAILED`, `ROLLED_BACK`), `import_strategy`, `target_scenario_id`, `imported_record_count`, `skipped_record_count`, `rejected_record_count`, `actor_user_id` (`FK -> users.id`), `details_json`, `error_message`, `created_at`.

---

## 3. PostgreSQL Live Verification Evidence

Verified via live `alembic current` and `backend/tests/test_postgres_integration.py`:
- All 17 PostgreSQL public tables present (`14` Phase 1–3 tables + `datasets`, `dataset_validation_issues`, `dataset_import_history`).
- Alembic version table reports `14e14f09a95a`.
- Transactional inserts and `ON DELETE CASCADE` verified directly against live PostgreSQL 18.
