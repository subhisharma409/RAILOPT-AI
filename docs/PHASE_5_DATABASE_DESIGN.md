# RailOpt AI — Phase 5 Database Design & Alembic Migrations

**Document Version:** 1.0.0  
**Database Engine:** PostgreSQL 18.4 (Port `5433`, Database `railopt_db`)  
**Alembic Head Revision:** `3d00024259e4` (`004_phase5_optimization_models`)  

---

## 1. Migration Progression

| Revision | Parent | Description | Status |
| :--- | :--- | :--- | :--- |
| `001_initial_models` | *base* | Phase 1 foundational tables | Applied |
| `41386aef0901` | `001_initial_models` | Phase 3 railway domain models | Applied |
| `14e14f09a95a` | `41386aef0901` | Phase 4 ingestion & data quality tables | Applied |
| `3d00024259e4` | `14e14f09a95a` | **Phase 5**: `optimization_configurations`, `optimization_runs`, `optimization_candidates` | **Applied (Head)** |

---

## 2. Phase 5 Relational Tables

### 2.1 `optimization_configurations`
- Stores global default objective weights (`w1_train_delay` .. `w6_schedule_change`), execution limits (`time_limit_seconds`, `granularity_minutes`, `max_candidates_per_task`, `max_tasks_per_request`), `updated_by_id` (`FK -> users.id`), and timestamps.

### 2.2 `optimization_runs`
- Traceable solver run ledger: `run_uid` (Unique), `scenario_id` (`FK -> scenarios.id ON DELETE SET NULL`), `scenario_code`, `scenario_name`, `dataset_uid`, `solver_name`, `solver_version`, `solver_status`, `execution_time_ms`, `num_decision_variables`, `num_constraints`, `objective_value`, JSON snapshots (`request_params_json`, `weights_json`, `baseline_summary_json`, `comparison_json`, `hard_constraints_json`, `soft_constraints_json`, `explanations_json`, `warnings_json`, `unscheduled_tasks_json`), review state (`selected_candidate_uid`, `review_status`, `reviewed_by_id`, `review_notes`, `reviewed_at`), `created_by_id`, and `safety_disclaimer`.

### 2.3 `optimization_candidates`
- Linked to `optimization_runs.id` via `ON DELETE CASCADE`.
- Stores `candidate_uid`, `task_code`, `task_title`, `track_section_id`, `start_time`, `end_time`, `duration_minutes`, `deviation_minutes`, `is_baseline`, `is_selected`, `is_feasible`, `rank_order`, `solver_status`, `objective_score`, `objective_breakdown_json`, `affected_trains_count`, `affected_high_priority_count`, `estimated_delay_minutes`, `max_individual_delay_minutes`, `impacted_trains_json`, `hard_constraint_violations_json`, `selection_rationale`, and `rejection_reason`.
