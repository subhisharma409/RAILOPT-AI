"""Tests for system information and root metadata."""

from fastapi.testclient import TestClient


def test_system_info_endpoint(client: TestClient):
    response = client.get("/api/v1/system/info")
    assert response.status_code == 200
    data = response.json()
    assert data["project_name"] == "RailOpt AI"
    assert data["version"] == "0.1.0"
    assert data["api_prefix"] == "/api/v1"
    assert "safety_disclaimer" in data
    assert "decision-support" in data["safety_disclaimer"].lower()
    assert "SYNTHETIC" in data["supported_data_sources"]


def test_root_endpoint(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "RailOpt AI"
    assert data["status"] == "operational"
    assert "notice" in data
