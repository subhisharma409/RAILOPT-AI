"""Maintenance Block API endpoint tests."""

import pytest
from fastapi.testclient import TestClient


def test_list_maintenance_blocks(client: TestClient):
    """GET /api/v1/maintenance-blocks returns default drafts."""
    res = client.get("/api/v1/maintenance-blocks")
    assert res.status_code == 200
    blocks = res.json()
    assert isinstance(blocks, list)
    assert len(blocks) >= 2


def test_create_and_update_block(client: TestClient):
    """POST /api/v1/maintenance-blocks creates a draft and PUT updates it."""
    payload = {
        "title": "Aligarh Junction Switch Renewal",
        "block_code": "BLK-ALJN-SW-01",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "track_section_id": "SEC-GZB-CNB-DN",
        "direction": "DN",
        "maintenance_type": "Track Renewal",
        "start_time": "02:00",
        "end_time": "05:00",
        "requested_duration_minutes": 180,
        "priority": "High",
    }
    create_res = client.post("/api/v1/maintenance-blocks", json=payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["block_code"] == "BLK-ALJN-SW-01"

    update_payload = {"notes": "Urgent switch points refurbishment"}
    update_res = client.put(f"/api/v1/maintenance-blocks/{created['id']}", json=update_payload)
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["notes"] == "Urgent switch points refurbishment"
