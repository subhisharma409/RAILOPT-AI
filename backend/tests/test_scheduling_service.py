"""Scheduling conflict evaluation and candidate generation tests."""

import pytest
from fastapi.testclient import TestClient
from backend.app.services.time_service import (
    time_to_minutes,
    minutes_to_time,
    is_interval_overlapping,
    calculate_duration_minutes,
)


def test_time_service_minutes_conversion():
    assert time_to_minutes("00:00") == 0
    assert time_to_minutes("01:30") == 90
    assert time_to_minutes("23:59") == 1439
    assert minutes_to_time(90) == "01:30"


def test_time_service_interval_overlapping():
    # Daytime non-overlapping
    assert not is_interval_overlapping("01:00", "03:00", "04:00", "06:00")
    # Daytime overlapping
    assert is_interval_overlapping("01:00", "04:00", "03:00", "05:00")
    # Overnight wrapping interval
    assert is_interval_overlapping("23:00", "02:00", "01:00", "03:00")
    assert is_interval_overlapping("23:00", "02:00", "22:30", "23:30")


def test_scheduling_evaluation_endpoint(client: TestClient):
    """POST /api/v1/scheduling/evaluate simulates train conflicts."""
    req_payload = {
        "scenario_id": "SCEN-01",
        "block_draft": {
            "title": "Ballast Tamping",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "direction": "UP",
            "maintenance_type": "Track Renewal",
            "start_time": "06:00",
            "end_time": "09:00",
            "requested_duration_minutes": 180,
            "priority": "High",
        },
    }
    res = client.post("/api/v1/scheduling/evaluate", json=req_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ["CONFLICT_DETECTED", "REQUIRES_REVIEW", "FEASIBLE_CANDIDATE"]
    assert "disclaimer" in data
    assert "NOT AN OPERATIONAL AUTHORIZATION" in data["disclaimer"]


def test_candidate_windows_generation_endpoint(client: TestClient):
    """POST /api/v1/scheduling/candidates returns 3 ranked window alternatives."""
    req_payload = {
        "scenario_id": "SCEN-01",
        "block_draft": {
            "title": "Night Tamping",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "direction": "UP",
            "maintenance_type": "Ballast Tamping",
            "start_time": "01:00",
            "end_time": "04:30",
            "requested_duration_minutes": 210,
            "priority": "High",
        },
    }
    res = client.post("/api/v1/scheduling/candidates", json=req_payload)
    assert res.status_code == 200
    data = res.json()
    candidates = data["candidates"]
    assert len(candidates) == 3
    for cand in candidates:
        assert "id" in cand
        assert "feasibilityScore" in cand
        assert "totalDelayMinutes" in cand
        assert "badge" in cand
