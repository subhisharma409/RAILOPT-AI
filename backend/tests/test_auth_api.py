"""Authentication and RBAC API tests."""

import pytest
from fastapi.testclient import TestClient


def test_auth_login_successful(client: TestClient):
    """POST /api/v1/auth/login validates credentials and issues JWT token."""
    res = client.post("/api/v1/auth/login", json={
        "username": "controller_01",
        "password": "railopt123",
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in_minutes"] > 0


def test_auth_login_invalid_credentials(client: TestClient):
    """POST /api/v1/auth/login rejects wrong passwords."""
    res = client.post("/api/v1/auth/login", json={
        "username": "controller_01",
        "password": "wrongpassword",
    })
    assert res.status_code == 401


def test_auth_get_profile_with_token(client: TestClient):
    """GET /api/v1/auth/me returns controller identity when authenticated."""
    login_res = client.post("/api/v1/auth/login", json={
        "username": "controller_01",
        "password": "railopt123",
    })
    token = login_res.json()["access_token"]

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    profile = me_res.json()
    assert profile["username"] == "controller_01"
    assert profile["role"] == "CONTROLLER"
