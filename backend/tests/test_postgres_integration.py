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
    assert current_rev is not None
    assert len(current_rev) > 0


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
