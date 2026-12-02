# RailOpt AI — Phase 6 Uncertainty Estimation & Calibration

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Regression Interval Calibration
For `TRAIN_DELAY`, `TRAFFIC_DENSITY`, and `MAINTENANCE_IMPACT`, every model stores empirical residual quantiles (`q10`, `q90`) computed strictly on the held-out **validation split** (`val_df`) — never on `train_df` (which would underestimate uncertainty) and never on `test_df`.
- **Prediction Interval:** `[max(min_clip, y_hat + q10), y_hat + q90]` labeled `EMPIRICAL_INTERVAL` (`confidence_level = 0.80`).
- **Fallback Guard:** If residual quantiles are missing from an artifact bundle, inference returns `{"status": "UNCERTAINTY_NOT_ESTABLISHED"}` rather than guessing intervals.

**Observed Live Intervals (`benchmark_phase6.py`):**
- `TRAIN_DELAY` (`Express 12001`): `35.95 min` with 80% interval `[27.89, 44.27] min` (`width = 16.38 min`).
- `MAINTENANCE_IMPACT` (`SEC-NDLS-GZB-UP`, 180m): `200.03 min` with 80% interval `[182.02, 224.07] min`.

## 2. Classification Probability & Margin
For `DISRUPTION_RISK`, `RandomForestClassifier(balanced)` outputs multiclass probabilities (`predict_proba`), `max_probability`, `probability_margin = p1 - p2`, and held-out **Multiclass Brier Score (`0.5181`)** + **ROC-AUC OvR (`0.7520`)**.
