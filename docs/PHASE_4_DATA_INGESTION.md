# RailOpt AI — Phase 4 Data Ingestion & Canonical Normalization Specification

**Document Version:** 1.0.0  
**Date:** 2026-12-02  

---

## 1. Ingestion Pipeline Stages

Every dataset uploaded to `POST /api/v1/datasets/upload` flows deterministically through the following stages:

1. **Pre-Flight Security & Encoding Validation (`ingestion_storage_service.py`)**:
   - Rejects path traversal sequences (`../`, `..\\`), null bytes, and unsafe filenames.
   - Enforces allowed extensions (`.csv`, `.json`) and allowed MIME types.
   - Enforces non-empty payload and `5 MB` (`5,242,880` bytes) synchronous file size cap.
   - Validates strict `UTF-8` / `UTF-8-SIG` decoding.
   - Computes `SHA-256` content fingerprint and blocks blind duplicate uploads matching both `content_sha256` and `version`.
   - Stores raw untrusted bytes on disk inside gitignored `backend/storage/datasets/` under a generated UUID filename.
2. **Parsing (`parsing_service.py`)**:
   - **CSV**: Parses via `csv.reader`, skips completely blank lines, rejects empty/duplicate headers, catches ragged column counts per row without crashing, and caps record count at `5,000` rows.
   - **JSON**: Supports top-level object arrays `[...]`, entity envelopes (`{"trains": [...]}`, `{"stations": [...]}`, `{"track_sections": [...]}`, `{"maintenance_blocks": [...]}`, `{"records": [...]}`), and Phase 2 Scenario Bundles (`{"name": ..., "trains": [...]}`).
3. **Canonical Field Mapping & Normalization (`normalization_service.py`)**:
   - Supports 4 canonical categories: `TRAIN_TIMETABLE`, `STATIONS`, `TRACK_SECTIONS`, `MAINTENANCE_BLOCKS`.
   - Explicit header alias resolution (e.g., `train_no` / `service_no` $\rightarrow$ `train_number`, `dept_time` / `dep` $\rightarrow$ `departure_time`, `from_station` $\rightarrow$ `origin`, `section_code` $\rightarrow$ `track_section`).
   - Normalizes:
     - **24-hour times**: `6:00`, `06.00`, `0600`, `06:00:00` $\rightarrow$ `06:00`.
     - **Station codes & unambiguous corridor names**: `New Delhi` $\rightarrow$ `NDLS`, `Ghaziabad Jn` $\rightarrow$ `GZB`, `Aligarh` $\rightarrow$ `ALJN`, `Tundla Jn` $\rightarrow$ `TDL`, `Etawah` $\rightarrow$ `ETW`, `Kanpur Central` $\rightarrow$ `CNB`. Multi-word unknown names are **never silently guessed** and remain flagged for operator review.
     - **Track section codes**: `NDLS-GZB-UP` / `sec-ndls-gzb-up` $\rightarrow$ `SEC-NDLS-GZB-UP`; unknown section codes are preserved raw so referential validation blocks approval.
     - **Directions**: `U`/`UP MAIN` $\rightarrow$ `UP`, `D`/`DOWN`/`DOWN MAIN` $\rightarrow$ `DN`, `BI`/`BIDIRECTIONAL` $\rightarrow$ `BOTH`.
     - **Train Categories**: `EXP`/`SHATABDI`/`RAJDHANI`/`SUPERFAST` $\rightarrow$ `Express`, `PASS`/`MEMU`/`EMU`/`LOCAL` $\rightarrow$ `Passenger`, `FRT`/`GOODS`/`COAL` $\rightarrow$ `Freight`, `SPL`/`TOWER` $\rightarrow$ `Special`.
     - **Priorities**: `1`/`P1`/`URGENT`/`CRITICAL` $\rightarrow$ `High`, `2`/`P2`/`MED`/`NORMAL` $\rightarrow$ `Medium`, `3`/`P3`/`L` $\rightarrow$ `Low`.
4. **Validation, Duplicate Detection & Quality Scoring** (see `PHASE_4_DATA_VALIDATION.md`).
5. **Controller Review & Controlled Workflow Persistence (`dataset_ingestion_service.py`)**:
   - Dataset enters `AWAITING_REVIEW` (or `VALIDATION_FAILED` if blocking errors exist).
   - Authorized `CONTROLLER` / `ADMIN` approves or rejects.
   - Upon `POST /api/v1/datasets/{id}/import`, records persist inside a SQLAlchemy nested savepoint (`db.begin_nested()`) using one of four explicit strategies:
     - `CREATE_NEW_SCENARIO` (default for timetables; prevents overwriting active scenarios)
     - `IMPORT_INTO_SCENARIO` (inserts non-conflicting records into selected target)
     - `MERGE_COMPATIBLE` (updates matching non-conflicting records safely)
     - `REJECT_CONFLICTS` (strict atomic rollback if any duplicate/conflict exists)

---

## 2. Synchronous Processing Limitations

- Files are processed synchronously in-memory up to `5 MB` and `5,000` records to avoid introducing distributed worker/broker infrastructure (Celery/Redis) outside the approved architecture.
- Datasets exceeding `5 MB` or `5,000` records are safely rejected upfront with actionable HTTP `400` / validation feedback.
