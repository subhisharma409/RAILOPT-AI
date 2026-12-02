# RailOpt AI — Phase 4 System Architecture

**Document Version:** 1.0.0  
**Phase:** Phase 4 of 8 (*Railway Data Ingestion, Normalization, Validation & Data Quality Infrastructure*)  
**Date:** 2026-12-02  
**Status:** IMPLEMENTED & VERIFIED  

---

## 1. Architectural Overview

Phase 4 extends the Phase 1–3 RailOpt AI platform with a complete, security-hardened, transactional railway data ingestion pipeline. Rather than replacing existing Phase 2/3 state management (`ScenarioContext.jsx`) or redesigning existing dashboards, Phase 4 plugs directly into the PostgreSQL domain layer and existing `/api/v1/` FastAPI architecture.

```
+----------------------------------------------------------------------------------------+
|                        FRONTEND DATASET MANAGEMENT WORKSPACE                           |
|  Route: /datasets (`frontend/src/pages/Datasets/index.jsx`)                            |
|  - Auth & Role Session Panel (`controller_01`, `admin_01`, `operator_01`, `auditor_01`)|
|  - Dataset Catalog & Registered Data Sources Registry                                  |
|  - Untrusted CSV/JSON Upload Panel (Client pre-validation + multipart FormData)        |
|  - Preview & Canonical Field Mappings Viewer (Raw vs Canonical toggle, cell issues)    |
|  - Validation Rules & 5-Dimension Quality Score Breakdown                              |
|  - Controller Review, Approval/Rejection & Controlled Workflow Import                  |
|  - Immutable Provenance & Ingestion Job Audit History                                  |
+----------------------------------------------------------------------------------------+
                                           |
               Bearer JWT + Multipart/JSON (`frontend/src/services/api.js`)
                                           v
+----------------------------------------------------------------------------------------+
|                         FASTAPI INGESTION & RBAC API LAYER                             |
|  - `/api/v1/data-sources` (`ADMIN`, `CONTROLLER`, `OPERATOR`, `AUDITOR` RBAC)          |
|  - `/api/v1/datasets` (`upload`, `preview`, `validate`, `quality`, `approve`,          |
|                        `reject`, `import`, `history`, `status`)                        |
+----------------------------------------------------------------------------------------+
                                           |
                                           v
+----------------------------------------------------------------------------------------+
|                         PHASE 4 INGESTION PIPELINE SERVICES                            |
|  1. `ingestion_storage_service.py` : Extension/MIME/size/UTF-8 check, UUID disk store  |
|  2. `parsing_service.py`           : Safe CSV & JSON parser (5,000 record limit)       |
|  3. `normalization_service.py`     : Alias mapping, canonical HH:MM, station/category  |
|  4. `validation_service.py`        : Structural, Referential, Domain, Quality rules    |
|  5. `data_quality_service.py`      : Deterministic 5-dimension quality scorer          |
|  6. `dataset_ingestion_service.py` : State machine + savepoint transactional import    |
+----------------------------------------------------------------------------------------+
                                           |
                                           v
+----------------------------------------------------------------------------------------+
|                       POSTGRESQL 18 PERSISTENCE & WORKFLOW SYNC                        |
|  - Phase 4 Tables: `data_sources` (extended), `datasets`, `dataset_validation_issues`, |
|                    `dataset_import_history`                                            |
|  - Phase 3 Targets: `scenarios`, `trains`, `stations`, `track_sections`,               |
|                     `maintenance_blocks`, `audit_logs`                                 |
+----------------------------------------------------------------------------------------+
```

---

## 2. Preserved Architectural Boundaries

- **Existing Phase 1–3 Stack Preserved**: React 18 + Vite + Tailwind CSS + Lucide React + Recharts frontend; Python + FastAPI + Pydantic v2 + SQLAlchemy 2.x + Alembic + PostgreSQL 18 backend.
- **Unchanged Existing Screens**: `/dashboard`, `/controller`, `/operations`, `/passengers`, `/optimization`, `/maintenance`, `/network`, `/analytics`, and `/settings` retain their exact Phase 2/3 layouts and components.
- **Synchronized Workflow State**: Once the backend confirms dataset persistence (`POST /api/v1/datasets/{id}/import`), `Datasets` triggers `ScenarioContext.refreshFromBackend()`, making imported scenarios, trains, stations, track sections, and maintenance blocks immediately live across Section Controller, Operations, Passenger Info, and Optimization dashboards.
- **Non-Operational Safety Boundary**: All datasets remain planning/simulation inputs (`SYNTHETIC` or user-uploaded). No direct railway interlocking, signaling, or live Indian Railways feeds are integrated.
