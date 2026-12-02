"""PostgreSQL 18 Integration Tests for RailOpt AI.
Verifies actual PostgreSQL persistence, schema tables, foreign keys, and transaction semantics.
Runs strictly against live PostgreSQL 18 on port 5433.
"""

import os
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from backend.app.models.corridor import Corridor
from backend.app.models.scenario import Scenario
from backend.app.models.train import Train
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.scheduling_evaluation import SchedulingEvaluation
from backend.app.models.candidate_window import CandidateWindow
from backend.app.models.user import User
from backend.app.models.role import Role
from backend.app.models.data_source import DataSource
from backend.app.models.dataset import Dataset
from backend.app.models.dataset_validation_issue import DatasetValidationIssue
from backend.app.models.dataset_import_history import DatasetImportHistory
from backend.app.models.optimization_configuration import OptimizationConfiguration
from backend.app.models.optimization_run import OptimizationRun
from backend.app.models.optimization_candidate import OptimizationCandidate
from backend.app.models.ml_model import MLModel
from backend.app.models.ml_prediction import MLPrediction
from backend.app.models.ml_monitoring_record import MLMonitoringRecord

POSTGRES_TEST_URL = os.getenv(
    "POSTGRES_TEST_URL",
    "postgresql+psycopg2://railopt_user:railopt_password@127.0.0.1:5433/railopt_db",
)


@pytest.fixture(scope="module")
def pg_session():
    """Provides a dedicated session to the live PostgreSQL 18 instance."""
    try:
        engine = create_engine(POSTGRES_TEST_URL, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"PostgreSQL 18 is not available on {POSTGRES_TEST_URL}: {exc}")

    SessionMaker = sessionmaker(bind=engine)
    session = SessionMaker()
    try:
        yield session
    finally:
        session.close()


def test_postgresql_live_connection_and_version(pg_session):
    """Verifies that the database dialect is PostgreSQL and reports version."""
    result = pg_session.execute(text("SELECT version();")).scalar()
    assert result is not None
    assert "PostgreSQL" in result


def test_postgresql_public_tables_exist(pg_session):
    """Verifies that all railway domain tables exist in PostgreSQL schema."""
    expected_tables = {
        "users",
        "roles",
        "corridors",
        "scenarios",
        "trains",
        "track_sections",
        "stations",
        "maintenance_categories",
        "maintenance_blocks",
        "scheduling_evaluations",
        "candidate_windows",
        "audit_logs",
        "data_sources",
        "datasets",
        "dataset_validation_issues",
        "dataset_import_history",
        "optimization_configurations",
        "optimization_runs",
        "optimization_candidates",
        "ml_models",
        "ml_predictions",
        "ml_monitoring_records",
        "alembic_version",
    }
    rows = pg_session.execute(
        text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';")
    ).fetchall()
    existing_tables = {row[0] for row in rows}
    missing = expected_tables - existing_tables
    assert not missing, f"Missing tables in PostgreSQL: {missing}"


def test_postgresql_alembic_version_at_head(pg_session):
    """Verifies that Alembic migration head is applied in PostgreSQL."""
    current_rev = pg_session.execute(text("SELECT version_num FROM alembic_version;")).scalar()
    assert current_rev == "0bea2e8da565"


def test_postgresql_scenario_and_train_persistence(pg_session):
    """Verifies transactional persistence of Scenarios and Trains in PostgreSQL."""
    test_scen_code = "SCEN-TEST-PG-01"
    existing = pg_session.query(Scenario).filter(Scenario.scenario_id == test_scen_code).first()
    if existing:
        pg_session.query(Train).filter(Train.scenario_id == existing.id).delete()
        pg_session.delete(existing)
        pg_session.commit()

    scenario = Scenario(
        scenario_id=test_scen_code,
        name="PostgreSQL Integration Test Scenario",
        corridor_name="Northern Corridor (NDLS - CNB)",
        is_default=False,
        is_custom=True,
    )
    pg_session.add(scenario)
    pg_session.commit()

    train = Train(
        train_id="t-TEST-9999",
        scenario_id=scenario.id,
        train_number="TEST-9999",
        train_name="PostgreSQL Express",
        category="Express",
        origin="NDLS",
        destination="CNB",
        priority="High",
        departure_time="07:00",
        arrival_time="11:00",
        track_section="SEC-NDLS-GZB-UP",
        direction="UP",
        status="SCHEDULED",
    )
    pg_session.add(train)
    pg_session.commit()

    # Query back
    saved_train = pg_session.query(Train).filter(Train.train_number == "TEST-9999").first()
    assert saved_train is not None
    assert saved_train.train_name == "PostgreSQL Express"
    assert saved_train.scenario_id == scenario.id

    # Clean up test rows
    pg_session.delete(saved_train)
    pg_session.delete(scenario)
    pg_session.commit()


def test_postgresql_foreign_key_and_unique_constraints(pg_session):
    """Verifies that duplicate train_number in same scenario fails unique constraint in PostgreSQL."""
    test_scen_code = "SCEN-TEST-UQ-01"
    existing = pg_session.query(Scenario).filter(Scenario.scenario_id == test_scen_code).first()
    if existing:
        pg_session.query(Train).filter(Train.scenario_id == existing.id).delete()
        pg_session.delete(existing)
        pg_session.commit()

    scenario = Scenario(
        scenario_id=test_scen_code,
        name="Unique Constraint Test Scenario",
        corridor_name="Northern Corridor (NDLS - CNB)",
    )
    pg_session.add(scenario)
    pg_session.commit()

    t1 = Train(
        train_id="t-UQ-111-A",
        scenario_id=scenario.id,
        train_number="UQ-111",
        train_name="First Rake",
        category="Freight",
        origin="NDLS",
        destination="GZB",
        priority="Medium",
        departure_time="02:00",
        arrival_time="03:00",
        track_section="SEC-NDLS-GZB-UP",
        direction="UP",
    )
    pg_session.add(t1)
    pg_session.commit()

    t2 = Train(
        train_id="t-UQ-111-B",
        scenario_id=scenario.id,
        train_number="UQ-111",  # Duplicate number in same scenario
        train_name="Duplicate Rake",
        category="Freight",
        origin="NDLS",
        destination="GZB",
        priority="Low",
        departure_time="04:00",
        arrival_time="05:00",
        track_section="SEC-NDLS-GZB-UP",
        direction="UP",
    )
    pg_session.add(t2)
    with pytest.raises(Exception):
        pg_session.commit()
    pg_session.rollback()

    # Clean up
    pg_session.query(Train).filter(Train.scenario_id == scenario.id).delete()
    pg_session.delete(scenario)
    pg_session.commit()


def test_postgresql_dataset_provenance_and_cascade(pg_session):
    """Verifies Phase 4 Dataset, ValidationIssue, and ImportHistory persistence and cascade delete in PostgreSQL."""
    ds_uid = "DS-PG-INTEGRATION-01"
    existing = pg_session.query(Dataset).filter(Dataset.dataset_uid == ds_uid).first()
    if existing:
        pg_session.delete(existing)
        pg_session.commit()

    ds = Dataset(
        dataset_uid=ds_uid,
        name="PostgreSQL Ingestion Integration Test",
        dataset_category="TRAIN_TIMETABLE",
        file_format="CSV",
        original_filename="pg_test.csv",
        storage_path="pg_test_uuid.csv",
        file_size_bytes=128,
        content_sha256="a" * 64,
        version="1.0",
        status="AWAITING_REVIEW",
        validation_status="PASSED",
        record_count=1,
        valid_record_count=1,
        invalid_record_count=0,
        quality_score=100.0,
    )
    pg_session.add(ds)
    pg_session.flush()

    issue = DatasetValidationIssue(
        dataset_id=ds.id,
        rule_id="QUAL-PG-01",
        category="DATA_QUALITY",
        severity="INFO",
        row_number=2,
        message="PostgreSQL persistence test issue",
    )
    hist = DatasetImportHistory(
        dataset_id=ds.id,
        job_uid="JOB-PG-TEST-01",
        action="VALIDATE",
        status="SUCCESS",
        imported_record_count=0,
    )
    pg_session.add_all([issue, hist])
    pg_session.commit()

    assert pg_session.query(DatasetValidationIssue).filter(DatasetValidationIssue.dataset_id == ds.id).count() == 1
    assert pg_session.query(DatasetImportHistory).filter(DatasetImportHistory.dataset_id == ds.id).count() == 1

    # Cascade delete check
    pg_session.delete(ds)
    pg_session.commit()

    assert pg_session.query(DatasetValidationIssue).filter(DatasetValidationIssue.dataset_id == ds.id).count() == 0
    assert pg_session.query(DatasetImportHistory).filter(DatasetImportHistory.dataset_id == ds.id).count() == 0


def test_postgresql_optimization_run_persistence_and_cascade(pg_session):
    """Verifies Phase 5 OptimizationRun and OptimizationCandidate persistence and cascade delete in PostgreSQL."""
    run_uid = "OPT-PG-TEST-01"
    existing = pg_session.query(OptimizationRun).filter(OptimizationRun.run_uid == run_uid).first()
    if existing:
        pg_session.delete(existing)
        pg_session.commit()

    run = OptimizationRun(
        run_uid=run_uid,
        scenario_code="SCEN-01",
        scenario_name="Northern Corridor Peak Timetable",
        solver_name="OR-Tools CP-SAT",
        solver_version="9.15",
        solver_status="OPTIMAL",
        execution_time_ms=12.4,
        num_decision_variables=12,
        num_constraints=1,
        objective_value=0.5,
        request_params_json={"scenario_id": "SCEN-01"},
        weights_json={"w1_train_delay": 3.0},
    )
    pg_session.add(run)
    pg_session.flush()

    cand = OptimizationCandidate(
        run_id=run.id,
        candidate_uid="T-PG-ALT-01",
        task_code="T-PG",
        task_title="PG Test Task",
        track_section_id="SEC-NDLS-GZB-UP",
        start_time="01:00",
        end_time="04:00",
        duration_minutes=180,
        is_selected=True,
        is_feasible=True,
        rank_order=1,
        objective_score=0.5,
        objective_breakdown_json={"weighted": {"train_delay_cost": 0.0}},
    )
    pg_session.add(cand)
    pg_session.commit()

    assert pg_session.query(OptimizationCandidate).filter(OptimizationCandidate.run_id == run.id).count() == 1

    pg_session.delete(run)
    pg_session.commit()

    assert pg_session.query(OptimizationCandidate).filter(OptimizationCandidate.run_id == run.id).count() == 0


def test_postgresql_ml_model_prediction_monitoring_persistence(pg_session):
    """Verifies Phase 6 MLModel, MLPrediction, and MLMonitoringRecord persistence & cascade in PostgreSQL."""
    model_uid = "ML-PG-TEST-01"
    existing = pg_session.query(MLModel).filter(MLModel.model_uid == model_uid).first()
    if existing:
        pg_session.delete(existing)
        pg_session.commit()

    m = MLModel(
        model_uid=model_uid,
        task_type="TRAIN_DELAY",
        model_name="PG Test Delay Regressor",
        algorithm_name="RidgeRegression",
        model_version="v1.0.0",
        status="EVALUATED",
        data_source_type="SYNTHETIC_EXPERIMENT",
        classification_badge="SYNTHETIC-DATA-BASED EXPERIMENT",
        random_seed=42,
        feature_list_json=["hour", "prior_hour_density"],
        hyperparameters_json={"alpha": 1.0},
        training_metadata_json={"train_rows": 100},
        metrics_json={"mae": 5.2},
        baseline_metrics_json={"mae": 9.8},
        comparison_summary_json={"beats_baseline": True},
        feature_importance_json=[{"feature": "prior_hour_density", "importance": 0.7}],
        training_stats_json={"numeric": {}},
        artifact_path="backend/storage/models/ML-PG-TEST-01.joblib",
        artifact_sha256="a" * 64,
    )
    pg_session.add(m)
    pg_session.flush()

    p = MLPrediction(
        prediction_uid="PRED-PG-TEST-01",
        model_id=m.id,
        model_uid=model_uid,
        task_type="TRAIN_DELAY",
        entity_reference="12001",
        data_source_type="SYNTHETIC_EXPERIMENT",
        classification_badge="SYNTHETIC-DATA-BASED EXPERIMENT",
        input_features_json={"hour": 8},
        missing_features_json=[],
        predicted_value_json={"predicted_delay_minutes": 11.4},
        uncertainty_json={"lower_bound": 4.2, "upper_bound": 18.6},
        explanation_json=[{"feature": "prior_hour_density", "local_effect": 3.2}],
        warnings_json=[],
    )
    mon = MLMonitoringRecord(
        monitor_uid="MON-PG-TEST-01",
        model_id=m.id,
        model_uid=model_uid,
        task_type="TRAIN_DELAY",
        prediction_count=1,
        actual_outcome_count=0,
        drift_status="INSUFFICIENT_MONITORING_DATA",
        drift_metrics_json={"note": "test"},
        post_hoc_metrics_json={"status": "PENDING_ACTUAL_OUTCOMES"},
        alerts_json=[],
    )
    pg_session.add_all([p, mon])
    pg_session.commit()

    assert pg_session.query(MLPrediction).filter(MLPrediction.model_id == m.id).count() == 1
    assert pg_session.query(MLMonitoringRecord).filter(MLMonitoringRecord.model_id == m.id).count() == 1

    pg_session.delete(m)
    pg_session.commit()

    assert pg_session.query(MLPrediction).filter(MLPrediction.model_id == m.id).count() == 0
    assert pg_session.query(MLMonitoringRecord).filter(MLMonitoringRecord.model_id == m.id).count() == 0
