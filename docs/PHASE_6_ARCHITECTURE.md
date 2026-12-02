# RailOpt AI — Phase 6 Architecture

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. System Overview

Phase 6 adds an integrated, reproducible, explainable, and artifact-verified Machine Learning intelligence layer (`backend/app/modules/ml/`) connected to PostgreSQL 18 (`ml_models`, `ml_predictions`, `ml_monitoring_records`, and `optimization_runs.ai_integration_json`), FastAPI (`/api/v1/ml/*`), Phase 5 OR-Tools CP-SAT / Heuristic optimization, and the React frontend (`/predictive-intelligence` + optional toggle inside `/optimization`).

```
  PostgreSQL 18 (railway operational & ML tables)
         │
         ▼
  ┌──────────────────────────────────────────────────────────────────┐
  │  backend/app/modules/ml/                                         │
  │  • synthetic_data_service.py  (seed-controlled 60d experiments)  │
  │  • feature_engineering.py     (sufficiency, chronological split) │
  │  • training_service.py        (baseline vs multi-model selection)│
  │  • artifact_security.py       (path containment + SHA-256)       │
  │  • registry_service.py        (EVALUATED -> ACTIVE / ARCHIVED)   │
  │  • prediction_service.py      (80% intervals + local drivers)    │
  │  • predictive_maintenance_service.py (HEURISTIC INDICATOR only)  │
  │  • monitoring_service.py      (PSI, Z-shift, post-hoc outcomes)  │
  │  • phase5_adapter.py          (soft-only OR-Tools/Heuristic link)│
  └──────────────────────────────────────────────────────────────────┘
         │                                     │
         ▼                                     ▼
  FastAPI /api/v1/ml/*                Phase 5 OptimizationOrchestrator
  (RBAC: ADMIN/CONTROLLER/            (use_ai_predictions soft penalty;
   OPERATOR/AUDITOR)                   100% hard constraints preserved)
         │
         ▼
  React UI: /predictive-intelligence & /optimization
```

## 2. strict Architectural Boundaries

1. **Historical vs Synthetic Separation:** Real PostgreSQL tables currently hold static scheduled timetables without observed arrival/departure actuals or asset failure logs. All supervised ML pipelines run strictly labeled `SYNTHETIC-DATA-BASED EXPERIMENT`.
2. **Non-Auto-Promotion Governance:** Newly trained models register as `EVALUATED` and require explicit `ADMIN` promotion (`POST /api/v1/ml/models/{model_uid}/promote`) before active inference or Phase 5 integration.
3. **Zero Hard-Constraint Override:** `Phase5AIAdapter` applies normalized advisory penalties strictly to `is_feasible == True` slots; `is_feasible` and `hard_constraint_violations` remain invariant.
