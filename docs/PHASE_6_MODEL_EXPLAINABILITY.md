# RailOpt AI — Phase 6 Model Explainability

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Two-Tier Genuine Explainability

Every model and prediction provides transparent, non-fabricated attributions computed directly from the verified `sklearn.pipeline.Pipeline` model:

1. **Global Feature Importance (`feature_importance_json`):**
   - Computed during training via `sklearn.inspection.permutation_importance` (`n_repeats=5`, `random_state=seed`) strictly on the validation split (`val_df`), returning mean importance, standard deviation, and normalized share (`sum == 1.0`).
   - Top global drivers (`benchmark_phase6.py`):
     - `TRAIN_DELAY`: `active_maintenance_overlap` (`20.79%`), `category` (`20.06%`), `is_nocturnal` (`16.64%`).
     - `TRAFFIC_DENSITY`: `sin_hour` (`61.41%`), `track_section` (`29.82%`), `cos_hour` (`4.70%`).
     - `MAINTENANCE_IMPACT`: `scheduled_trains_in_window` (`57.44%`), `high_priority_trains_in_window` (`26.56%`), `duration_minutes` (`9.84%`).
     - `DISRUPTION_RISK`: `active_maintenance_overlap` (`97.68%`), `is_weekend` (`2.32%`).

2. **Local Sensitivity Explanations (`_compute_local_contributions`):**
   - Perturbs each input feature individually to the training distribution's median (numeric) or mode (categorical) and computes exact model output delta `local_effect = f(x) - f(x_perturbed)`, tagged `INCREASES_RISK_OR_DELAY`, `DECREASES_RISK_OR_DELAY`, or `NEUTRAL`.
   - For `ANOMALY_DETECTION`, per-feature deviation z-scores relative to `training_stats` pinpoint which metric triggered the anomaly.
