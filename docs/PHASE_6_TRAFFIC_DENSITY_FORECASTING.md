# RailOpt AI — Phase 6 Traffic Density Forecasting Model

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Formulation (`TRAFFIC_DENSITY`)
- **Dataset:** `7,200` hourly buckets across 5 NDLS–CNB track sections (`5,040` train / `1,080` val / `1,080` test; `leakage_checks_passed=true`).
- **Features:** `track_section` (one-hot encoded), `hour`, `day_of_week`, `is_weekend`, `sin_hour`, `cos_hour`, and strictly causal historical lags (`lag_1`, `lag_2`, `lag_prev_day`, `rolling_mean_4`).
- **Target:** `movement_count` per track section per 60-minute bucket.

## 2. Model Evaluation vs Seasonal Naive Baseline
- **Validation Selection (`val` MAE):**
  - `RandomForestRegressor`: `1.3905` (winner)
  - `HistGradientBoostingRegressor`: `1.3911`
  - `RidgeRegression`: `1.4303`
- **Held-Out Test Metrics:**
  - `RandomForestRegressor`: MAE `1.3691`, RMSE `1.7510`, R² `0.1988`, WAPE `47.17%`, MASE `0.7444`
  - `SeasonalNaiveBaseline(lag_prev_day)`: MAE `1.8787`, RMSE `2.4143`, R² `-0.5232`, WAPE `64.72%`
  - **Improvement:** `-27.13%` MAE reduction over seasonal naive baseline.
- **Top Features:** `sin_hour` (`61.41%`), `track_section` (`29.82%`), `cos_hour` (`4.70%`).

## 3. Autoregressive Multi-Hour Forecasting
`forecast_traffic_density(...)` iteratively rolls predicted movements into `lag_1`, `lag_2`, and `rolling_mean_4` over 1–24 hour horizons, attaching 80% empirical prediction intervals and congestion band classifications (`LOW < 3.0`, `MODERATE 3.0..4.99`, `HIGH >= 5.0`).
