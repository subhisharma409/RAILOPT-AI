# RailOpt AI — Phase 4 Data Validation & Data Quality Scoring

**Document Version:** 1.0.0  
**Date:** 2026-12-02  

---

## 1. Validation Engine Architecture (`validation_service.py`)

Validation findings are strictly categorized by both **Rule Category** and **Severity Level**:

- **Categories**: `STRUCTURAL`, `REFERENTIAL`, `DOMAIN_CONSISTENCY`, `DATA_QUALITY`
- **Severities**:
  - `ERROR`: Blocking defect. Prevents dataset approval (`POST /approve` returns HTTP `422`) and prevents persistence into operational planning workflows.
  - `WARNING`: Reviewable discrepancy (e.g., unregistered station code or conflict against baseline scenario). Visible in preview/validation reports without auto-blocking approval.
  - `INFO`: Informational advisory (e.g., overnight wrapping interval detected, unmapped optional extra columns).

### Implemented Rule Matrix

| Rule ID | Category | Severity | Scope & Condition |
| :--- | :--- | :--- | :--- |
| `STRUCT-000` / `STRUCT-PARSE` | STRUCTURAL | ERROR | Malformed CSV column count, invalid JSON, or cell length > 2000 chars |
| `STRUCT-TRN-01..07` | STRUCTURAL | ERROR | Missing/invalid `train_number`, `train_name`, `HH:MM` times, category, priority, or direction |
| `REF-TRN-01..04` | REFERENTIAL | ERROR/WARNING | Missing origin/destination (`ERROR`); station code outside registered catalog (`WARNING`) |
| `REF-TRN-05..06` | REFERENTIAL | ERROR | Missing or unrecognized `track_section` reference |
| `DOM-TRN-01` | DOMAIN_CONSISTENCY | ERROR | Duplicate `train_number` within uploaded dataset |
| `DOM-TRN-02` | DOMAIN_CONSISTENCY | WARNING | `train_number` already exists in baseline target scenario |
| `DOM-TRN-03..04` | DOMAIN_CONSISTENCY | ERROR | Identical `origin` & `destination`, or zero-minute transit duration |
| `QUAL-TRN-01` | DATA_QUALITY | INFO | Overnight transit interval detected (`arrival_time < departure_time`) |
| `STRUCT-STN-01..02`, `DOM-STN-01..02` | STRUCTURAL / DOMAIN | ERROR | Missing station code/name, duplicate code, or `number_of_platforms <= 0` |
| `STRUCT-SEC-01..03`, `REF-SEC-01..02`, `DOM-SEC-01` | STRUCTURAL / REF / DOM | ERROR/WARNING | Track section ID/name, positive `length_km`, station refs, duplicate `section_code` |
| `STRUCT-BLK-01..05`, `REF-BLK-01`, `DOM-BLK-01..02` | STRUCTURAL / REF / DOM | ERROR | Maintenance block code/title/times/direction, valid track section, duration > 0, duplicate block |
| `QUAL-BLK-01..02`, `QUAL-001` | DATA_QUALITY | WARNING/INFO | Non-standard maintenance category, overnight window notice, unmapped columns |

---

## 2. Deterministic Data Quality Scoring (`data_quality_service.py`)

Each dataset receives a deterministic, reproducible heuristic quality score (`0.0` to `100.0`) computed across five weighted dimensions:

1. **Completeness** (`weight = 0.25`):
   $$\text{Completeness} = \frac{\text{Populated Canonical Cells}}{\text{Total Records} \times \text{Expected Canonical Fields}} \times 100$$
2. **Validity** (`weight = 0.25`):
   $$\text{Validity} = \frac{\text{Total Records} - \text{Structural Failed Rows}}{\text{Total Records}} \times 100$$
3. **Uniqueness** (`weight = 0.20`):
   $$\text{Uniqueness} = \frac{\text{Total Records} - \text{Duplicate Rows}}{\text{Total Records}} \times 100$$
4. **Referential Integrity** (`weight = 0.15`):
   $$\text{Referential Integrity} = \frac{\text{Total Records} - \text{Referential Failed Rows}}{\text{Total Records}} \times 100$$
5. **Consistency** (`weight = 0.15`):
   $$\text{Consistency} = \frac{\text{Total Records} - \text{Consistency Failed Rows}}{\text{Total Records}} \times 100$$

**Overall Quality Formula:**
$$\text{Overall Score} = 0.25\cdot\text{Completeness} + 0.25\cdot\text{Validity} + 0.20\cdot\text{Uniqueness} + 0.15\cdot\text{ReferentialIntegrity} + 0.15\cdot\text{Consistency}$$

### Documented Limitations
- This score is a **heuristic planning data-quality metric** intended solely to assist controllers during dataset review.
- It is **not** a certified railway safety or operational reliability measurement.
- Identical dataset input, category, and corridor topology always produce identical scores.
