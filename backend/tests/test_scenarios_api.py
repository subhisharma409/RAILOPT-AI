"""Scenario API endpoint unit and integration tests."""

import pytest
from fastapi.testclient import TestClient


def test_list_scenarios(client: TestClient):
    """GET /api/v1/scenarios returns seeded baseline scenarios."""
    res = client.get("/api/v1/scenarios")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    scenario_ids = [s["scenario_id"] for s in data]
    assert "SCEN-01" in scenario_ids


def test_create_and_get_scenario(client: TestClient):
    """POST /api/v1/scenarios creates custom scenario and GET /{id} retrieves it."""
    payload = {
        "scenario_id": "SCEN-API-TEST-01",
        "name": "Custom Peak Afternoon Timetable",
        "description": "Simulation for afternoon passenger peaks",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
    }
    res = client.post("/api/v1/scenarios", json=payload)
    assert res.status_code == 201
    created = res.json()
    assert created["scenario_id"] == "SCEN-API-TEST-01"
    assert created["name"] == "Custom Peak Afternoon Timetable"

    get_res = client.get("/api/v1/scenarios/SCEN-API-TEST-01")
    assert get_res.status_code == 200
    detail = get_res.json()
    assert detail["name"] == "Custom Peak Afternoon Timetable"


def test_duplicate_scenario(client: TestClient):
    """POST /api/v1/scenarios/{id}/duplicate creates a full clone."""
    dup_res = client.post("/api/v1/scenarios/SCEN-01/duplicate")
    assert dup_res.status_code == 201
    dup_data = dup_res.json()
    assert "Copy" in dup_data["name"]
    assert dup_data["is_custom"] is True
    assert len(dup_data["trains"]) == 24


def test_delete_scenario(client: TestClient):
    """DELETE /api/v1/scenarios/{id} removes custom scenario."""
    # Create disposable scenario
    client.post("/api/v1/scenarios", json={
        "scenario_id": "SCEN-TO-DELETE",
        "name": "Temporary Scenario",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
    })

    del_res = client.delete("/api/v1/scenarios/SCEN-TO-DELETE")
    assert del_res.status_code in [200, 204]

    get_res = client.get("/api/v1/scenarios/SCEN-TO-DELETE")
    assert get_res.status_code == 404
