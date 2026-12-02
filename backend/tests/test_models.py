"""Tests verifying all 6 foundational database models."""

import pytest
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend.app.models.role import Role
from backend.app.models.user import User
from backend.app.models.station import Station
from backend.app.models.track_section import TrackSection
from backend.app.models.data_source import DataSource
from backend.app.models.audit_log import AuditLog
from backend.app.core.security import hash_password


def test_create_role(db_session: Session):
    role = Role(name="SECTION_CONTROLLER", description="Section Controller with block review privileges")
    db_session.add(role)
    db_session.commit()
    db_session.refresh(role)

    assert role.id is not None
    assert role.name == "SECTION_CONTROLLER"
    assert role.created_at is not None


def test_role_unique_name_constraint(db_session: Session):
    r1 = Role(name="DISPATCHER", description="First")
    r2 = Role(name="DISPATCHER", description="Duplicate")
    db_session.add(r1)
    db_session.commit()

    db_session.add(r2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_create_user_with_role(db_session: Session):
    role = Role(name="ADMIN", description="Administrator")
    db_session.add(role)
    db_session.commit()

    hashed = hash_password("SecureRail2026!")
    user = User(
        username="ctrl_01",
        email="ctrl01@railopt.local",
        hashed_password=hashed,
        full_name="Rajesh Sharma",
        role_id=role.id,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.username == "ctrl_01"
    assert user.is_active is True
    assert user.role.name == "ADMIN"


def test_create_station_and_track_section(db_session: Session):
    st1 = Station(code="NDLS", name="New Delhi Junction", zone="NR", division="DLI", number_of_platforms=16)
    st2 = Station(code="GZB", name="Ghaziabad Junction", zone="NR", division="DLI", number_of_platforms=6)
    db_session.add_all([st1, st2])
    db_session.commit()

    track = TrackSection(
        section_code="SEC-NDLS-GZB-UP",
        name="New Delhi to Ghaziabad Up Main",
        start_station_id=st1.id,
        end_station_id=st2.id,
        length_km=25.6,
        line_type="MAIN",
        electrification_type="25kV AC",
        max_permissible_speed_kmh=110,
        is_blocked=False,
    )
    db_session.add(track)
    db_session.commit()
    db_session.refresh(track)

    assert track.id is not None
    assert track.start_station.code == "NDLS"
    assert track.end_station.code == "GZB"
    assert track.is_blocked is False


def test_create_data_source(db_session: Session):
    ds = DataSource(
        source_identifier="SYNTH-CORRIDOR-NR-01",
        source_type="SYNTHETIC",
        name="Northern Railway Synthetic Timetable Feed",
        version="1.0.0",
        quality_status="VALIDATED",
        metadata_json={"train_count": 120, "corridor": "NDLS-CNB"},
    )
    db_session.add(ds)
    db_session.commit()
    db_session.refresh(ds)

    assert ds.id is not None
    assert ds.source_identifier == "SYNTH-CORRIDOR-NR-01"
    assert ds.metadata_json["train_count"] == 120


def test_create_audit_log(db_session: Session):
    user = User(
        username="auditor",
        email="auditor@railopt.local",
        hashed_password=hash_password("AuditPass!"),
    )
    db_session.add(user)
    db_session.commit()

    log = AuditLog(
        user_id=user.id,
        action="BLOCK_RECOMMENDATION_VIEWED",
        entity_type="TrackSection",
        entity_id="SEC-NDLS-GZB-UP",
        details={"viewed_by": "auditor", "reason": "Shift handover inspection"},
        ip_address="127.0.0.1",
    )
    db_session.add(log)
    db_session.commit()
    db_session.refresh(log)

    assert log.id is not None
    assert log.action == "BLOCK_RECOMMENDATION_VIEWED"
    assert log.user.username == "auditor"
