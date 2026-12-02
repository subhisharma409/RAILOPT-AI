# RailOpt AI — Phase 6 Delay & Maintenance Impact Prediction Models

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Train Arrival Delay (`TRAIN_DELAY`)
- **Provenance:** `SYNTHETIC-DATA-BASED EXPERIMENT` (`1,065` chronological synthetic rows: `745` train / `160` val / `160` test, strictly non-overlapping timestamps).
- **Candidate Selection (`val` MAE):** `RidgeRegression` (`5.5719m`) outperformed `HistGradientBoostingRegressor` (`5.8931m`) and `RandomForestRegressor` (`5.8994m`).
- **Held-Out Test Evaluation:** MAE `6.5793m`, RMSE `12.0213m`, R² `0.3002`, P90 Abs Error `11.9967m`, WAPE `35.65%`, MASE `0.7412` vs `DummyRegressor` MAE `9.6816m` (`-32.04%` error reduction).
- **Top Permutation Drivers:** `active_maintenance_overlap` (`20.79%`), `category` (`20.06%`), `is_nocturnal` (`16.64%`).
- **Sample Live Prediction (`ML-TRAIN_-7C095F68` on Express `12001` with active block overlap):** `35.95 min` (80% empirical interval `[27.89, 44.27] min`).

## 2. Maintenance Block Cumulative Impact (`MAINTENANCE_IMPACT`)
- **Provenance:** `SYNTHETIC-DATA-BASED EXPERIMENT` (`360` sequential block events: `251` train / `55` val / `54` test).
- **Candidate Selection (`val` MAE):** `RidgeRegression` (`14.8649m`) vs `HistGradientBoostingRegressor` (`18.4853m`) and `RandomForestRegressor` (`21.1124m`).
- **Held-Out Test Evaluation:** MAE `16.0324m`, RMSE `21.5535m`, R² `0.9701`, P90 Abs Error `35.3286m`, MASE `0.1786` vs `Phase3DeterministicHeuristic` MAE `50.8759m` (`-68.49%` error reduction).
- **Top Permutation Drivers:** `scheduled_trains_in_window` (`57.44%`), `high_priority_trains_in_window` (`26.56%`), `duration_minutes` (`9.84%`).
