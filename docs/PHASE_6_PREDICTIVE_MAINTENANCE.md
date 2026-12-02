# RailOpt AI — Phase 6 Predictive Maintenance & Asset Heuristics

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Scientific Honesty & Feasibility Assessment

Per `backend/app/modules/ml/predictive_maintenance_service.py` and PostgreSQL audit:
- `failure_prediction_supported`: **`false`**
- `status`: **`INSUFFICIENT_DATA`**
- `classification_badge`: **`HEURISTIC INDICATOR`**

**Missing Required Historical Data (`database_evidence`):**
1. Historical asset breakdown / rail fracture / OHE / signal failure incident logs (`asset_failure_records = 0`)
2. Ultrasonic Rail Flaw Detection (USFD) inspection records
3. Track geometry / axle-box / wayside IoT vibration telemetry

## 2. Implemented Descriptive Heuristics

Instead of fabricating synthetic equipment failure probabilities, `GET /api/v1/ml/predictive-maintenance/indicators` queries live PostgreSQL `maintenance_blocks` (`2` active drafts) and `optimization_runs`, returning per-section descriptive maintenance intensity (`total_blocks_requested`, `total_requested_minutes`, `high_priority_blocks`, `heuristic_intensity_score`, `intensity_level`) across all 5 static corridor sections with the explicit disclaimer:
`"Heuristic block-frequency indicator ONLY; NOT an asset failure probability."`
