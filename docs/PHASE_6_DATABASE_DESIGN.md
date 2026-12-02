# RailOpt AI — Phase 6 Database Design

**Mandatory Safety Notice:** `SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION.`

## 1. Alembic Migration Head
- **Revision:** `0bea2e8da565` (`005_phase6_ml_intelligence`) revising `3d00024259e4`.
- Verified live upgrade (`python -m alembic upgrade head`) and live PostgreSQL 18 schema tests (`test_postgres_integration.py`).

## 2. Phase 6 Tables & Extensions

1. **`ml_models` (`MLModel`):**
   - `model_uid` (`VARCHAR(64)`, unique indexed), `task_type`, `model_name`, `algorithm_name`, `model_version`, `status` (`REGISTERED`, `EVALUATED`, `ACTIVE`, `ARCHIVED`).
   - `data_source_type`, `classification_badge`, `dataset_uid`, `random_seed`.
   - JSON columns: `feature_list_json`, `hyperparameters_json`, `training_metadata_json`, `metrics_json`, `baseline_metrics_json`, `comparison_summary_json`, `feature_importance_json`, `training_stats_json`.
   - Security columns: `artifact_path`, `artifact_sha256`, `created_by_id`, `promoted_by_id`, `promoted_at`, `created_at`.

2. **`ml_predictions` (`MLPrediction`):**
   - `prediction_uid` (unique), `model_id` (FK `ml_models.id` `ON DELETE CASCADE`), `model_uid`, `task_type`, `entity_reference`, `scenario_code`.
   - `data_source_type`, `classification_badge`, `safety_disclaimer`.
   - `input_features_json`, `missing_features_json`, `predicted_value_json`, `uncertainty_json`, `explanation_json`, `warnings_json`.
   - Post-hoc evaluation fields: `actual_outcome_json`, `actual_error_json`, `outcome_recorded_by_id`, `outcome_recorded_at`.

3. **`ml_monitoring_records` (`MLMonitoringRecord`):**
   - `monitor_uid` (unique), `model_id` (FK `ml_models.id` `ON DELETE CASCADE`), `model_uid`, `task_type`.
   - `prediction_count`, `actual_outcome_count`, `drift_status`, `drift_metrics_json`, `post_hoc_metrics_json`, `alerts_json`, `created_at`.

4. **`optimization_runs.ai_integration_json` (Nullable `JSON`):**
   - Persists Phase 6 adapter provenance (`used_ai_predictions`, `status`, `hard_constraints_overridden`, `models_used`, `candidates_scored`, `sample_slot_insights`) alongside every Phase 5 solver run.
