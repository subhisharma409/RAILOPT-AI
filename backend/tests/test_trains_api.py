"""Train timetable API endpoint unit and integration tests."""

import pytest
from fastapi.testclient import TestClient


def test_list_trains_filtering(client: TestClient):
    """GET /api/v1/trains supports filtering by scenario and category."""
    res = client.get("/api/v1/trains?scenario_id=SCEN-01&category=Express")
    assert res.status_code == 200
    trains = res.json()
    assert len(trains) > 0
    for t in trains:
        assert t["category"] == "Express"


def test_create_and_delete_train(client: TestClient):
    """POST /api/v1/trains adds a train and DELETE removes it."""
    payload = {
        "scenario_id": "SCEN-01",
        "train_number": "TR-TEST-100",
        "train_name": "Test Express Rake",
        "category": "Express",
        "origin": "NDLS",
        "destination": "CNB",
        "priority": "High",
        "departure_time": "12:00",
        "arrival_time": "16:00",
        "track_section": "SEC-NDLS-GZB-UP",
        "direction": "UP",
        "status": "SCHEDULED",
    }
    create_res = client.post("/api/v1/trains", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["train_number"] == "TR-TEST-100"

    # Delete train
    del_res = client.delete(f"/api/v1/trains/{created['id']}")
    assert del_res.status_code in [200, 204]


def test_bulk_import_trains(client: TestClient):
    """POST /api/v1/trains/bulk-import imports multiple train records."""
    import_payload = {
        "replace_existing": False,
        "trains": [
            {
                "train_number": "IMP-01",
                "train_name": "Import Special 1",
                "category": "Special",
                "origin": "NDLS",
                "destination": "GZB",
                "priority": "Medium",
                "departure_time": "09:00",
                "arrival_time": "10:00",
                "track_section": "SEC-NDLS-GZB-UP",
                "direction": "UP",
            },
            {
                "train_number": "IMP-02",
                "train_name": "Import Special 2",
                "category": "Special",
                "origin": "GZB",
                "destination": "NDLS",
                "priority": "Low",
                "departure_time": "10:30",
                "arrival_time": "11:30",
                "track_section": "SEC-NDLS-GZB-DN",
                "direction": "DN",
            },
        ],
    }
    res = client.post("/api/v1/trains/bulk-import?scenario_id=SCEN-01", json=import_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["imported_count"] == 2
    assert "warnings" in data
