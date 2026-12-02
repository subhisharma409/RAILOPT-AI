"""Tests verifying centralized error handling format."""

from fastapi.testclient import TestClient


def test_404_not_found(client: TestClient):
    response = client.get("/api/v1/non-existent-endpoint")
    assert response.status_code == 404
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "HTTP_404"
    assert "message" in data["error"]
