# RailOpt AI — Phase 6 Error, Failure & Drift Analysis

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Quantitative Error Analysis & Residual Tails
- **`TRAIN_DELAY`:** Test MAE `6.5793m` vs `RMSE = 12.0213m` and `p90_abs_error = 11.9967m`. Notice RMSE > 1.8x MAE directly reflects the ~3% rare injected heavy-tail disruptions (`+35..65m`) that are intrinsically unpredicted from timetable features alone.
- **`DISRUPTION_RISK`:** Overall weighted F1 `0.6492` beats majority baseline (`0.3264`), while rare `HIGH` recall (`1/11` exact `HIGH`, `8/11` mapped `MEDIUM`) confirms minority threshold sensitivity near the `40m` boundary.
- **`ANOMALY_DETECTION`:** `IsolationForest` achieves `0.8571` recall but lower precision (`0.5455`, F1 `0.6667`) vs 1D delay Z-score (`F1 = 1.0`) because unsupervised multivariate splits also flag normal high-density maintenance combinations.

## 2. Live Drift & Post-Hoc Monitoring Evidence (`monitoring_service.py`)
From `benchmark_phase6.py` over `25` live `TRAIN_DELAY` predictions + `1` recorded actual outcome (`21.5m`):
- `drift_status`: **`WARNING_DATA_DRIFT`** (correctly detected distribution shift when scoring live `SCEN-01` corridor trains with higher active-block overlap than training base rate!)
- `post_hoc_metrics`: `status = COMPUTED`, `sample_count = 1`, `post_hoc_mae = 14.45`, `post_hoc_rmse = 14.45`.
- When `actual_outcome_count == 0`, monitoring explicitly emits `status = PENDING_ACTUAL_OUTCOMES` instead of fabricating accuracy.

## 3. Graceful Fallbacks & Phase 5 Safety Isolation
- If no `ACTIVE` ML model exists for a task, Phase 6 prediction endpoints return HTTP `404` cleanly while `Phase5AIAdapter` falls back to Phase 5 baseline optimization (`status = FALLBACK_NO_ACTIVE_MODEL`).
- During live comparison (`use_ai_predictions=False` vs `True`), `hard_constraints_preserved = True`, `slot_changed = False`, and objective delta shifted cleanly by soft penalty (`+0.1631`, from `2.95` to `3.1131`) without violating any hard rules.
