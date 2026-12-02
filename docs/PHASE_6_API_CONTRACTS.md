# RailOpt AI — Phase 6 API Contracts (`/api/v1/ml/*` & Optimization Extension)

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

| Method | Endpoint | Allowed Roles | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/ml/data-sufficiency` | `ADMIN`, `CONTROLLER`, `OPERATOR`, `AUDITOR` | Reports live PostgreSQL counts vs `INSUFFICIENT_DATA` / synthetic readiness. |
| `POST` | `/api/v1/ml/train` | `ADMIN` | Chronologically trains `{task_type, seed}` vs baseline; stores as `EVALUATED`. |
| `POST` | `/api/v1/ml/train-all-experiments` | `ADMIN` | Trains all 5 Phase 6 experiment pipelines cleanly with `seed=42`. |
| `GET` | `/api/v1/ml/models` | All 4 authenticated roles | Lists registered ML models (optional `task_type`, `status` filters). |
| `GET` | `/api/v1/ml/models/{model_uid}` | All 4 authenticated roles | Returns model metrics, baseline comparison, leakage report, SHA-256. |
| `POST` | `/api/v1/ml/models/{model_uid}/promote` | `ADMIN` | Promotes model to `ACTIVE` and archives previous active model for same task. |
| `POST` | `/api/v1/ml/models/{model_uid}/archive` | `ADMIN` | Archives a registered model (`status="ARCHIVED"`). |
| `POST` | `/api/v1/ml/predict/train-delay` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Predicts train arrival delay (interval) + disruption risk + drivers. |
| `POST` | `/api/v1/ml/predict/scenario-delays` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Batch scores persisted PostgreSQL scenario trains cleanly. |
| `POST` | `/api/v1/ml/predict/traffic-density` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Sequential 1–24h corridor section density forecast + intervals. |
| `POST` | `/api/v1/ml/predict/maintenance-impact` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Cumulative maintenance block delay + 80% uncertainty interval. |
| `POST` | `/api/v1/ml/anomalies/detect` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Runs IsolationForest + Z-score deviation checks on observations. |
| `GET` | `/api/v1/ml/predictive-maintenance/indicators` | All 4 authenticated roles | Returns DB-grounded `HEURISTIC INDICATOR` table + failure `INSUFFICIENT_DATA`. |
| `GET` | `/api/v1/ml/predictions` | All 4 authenticated roles | Lists persisted prediction audit log records. |
| `POST` | `/api/v1/ml/predictions/{prediction_uid}/actual-outcome` | `ADMIN`, `CONTROLLER` | Records observed outcome & computes genuine post-hoc error. |
| `GET` | `/api/v1/ml/monitoring/{model_uid}` | All 4 authenticated roles | Evaluates live PSI, mean-shift Z, prediction drift, and post-hoc errors. |
| `POST` | `/api/v1/ml/compare-optimization` | `ADMIN`, `CONTROLLER`, `OPERATOR` | Side-by-side Phase 5 baseline vs Phase 6 AI-assisted CP-SAT comparison. |

## Phase 5 `POST /api/v1/optimization/run` Extension
Accepts optional `use_ai_predictions: bool = false`, `ai_delay_weight: float = 0.5`, `ai_risk_weight: float = 0.5` and returns `ai_integration_json` on `OptimizationRunDetailResponse`.
