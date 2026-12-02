"""Phase 6 FastAPI Endpoints & RBAC Security Integration Tests."""

import os
from fastapi.testclient import TestClient


def _login(client: TestClient, username: str) -> dict:
    pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
    res = client.post("/api/v1/auth/login", json={"username": username, "password": pwd})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_ml_endpoints_require_auth_and_enforce_rbac(client: TestClient):
    """Verifies 401 unauthenticated and 403/200 RBAC matrix across all roles."""
    assert client.get("/api/v1/ml/data-sufficiency").status_code == 401
    assert client.get("/api/v1/ml/models").status_code == 401
    assert client.post("/api/v1/ml/train", json={"task_type": "TRAIN_DELAY"}).status_code == 401
    assert client.post("/api/v1/ml/predict/train-delay", json={}).status_code == 401

    admin_hdr = _login(client, "admin_01")
    ctrl_hdr = _login(client, "controller_01")
    op_hdr = _login(client, "operator_01")
    aud_hdr = _login(client, "auditor_01")

    # Sufficiency and indicators readable by all authenticated roles
    assert client.get("/api/v1/ml/data-sufficiency", headers=aud_hdr).status_code == 200
    ind_res = client.get("/api/v1/ml/predictive-maintenance/indicators", headers=aud_hdr)
    assert ind_res.status_code == 200
    assert ind_res.json()["failure_prediction_supported"] is False

    # Training restricted to ADMIN
    for hdr in (aud_hdr, op_hdr, ctrl_hdr):
        assert client.post("/api/v1/ml/train", headers=hdr, json={"task_type": "TRAIN_DELAY"}).status_code == 403

    train_res = client.post("/api/v1/ml/train", headers=admin_hdr, json={"task_type": "TRAIN_DELAY", "seed": 42})
    assert train_res.status_code == 201
    delay_uid = train_res.json()["model_uid"]
    assert train_res.json()["status"] == "EVALUATED"

    # Promotion restricted to ADMIN
    assert client.post(f"/api/v1/ml/models/{delay_uid}/promote", headers=ctrl_hdr).status_code == 403
    assert client.post(f"/api/v1/ml/models/{delay_uid}/promote", headers=op_hdr).status_code == 403
    prom_res = client.post(f"/api/v1/ml/models/{delay_uid}/promote", headers=admin_hdr)
    assert prom_res.status_code == 200
    assert prom_res.json()["status"] == "ACTIVE"

    # Inference forbidden for AUDITOR, allowed for OPERATOR/CONTROLLER/ADMIN
    assert client.post("/api/v1/ml/predict/train-delay", headers=aud_hdr, json={}).status_code == 403
    pred_res = client.post(
        "/api/v1/ml/predict/train-delay",
        headers=op_hdr,
        json={"train_number": "12001", "category": "Express", "priority": "High"},
    )
    assert pred_res.status_code == 200
    pred_uid = pred_res.json()["prediction_uid"]

    # Recording actual outcomes forbidden for OPERATOR & AUDITOR, allowed for CONTROLLER/ADMIN
    assert client.post(
        f"/api/v1/ml/predictions/{pred_uid}/actual-outcome",
        headers=op_hdr,
        json={"actual_value": 15.0},
    ).status_code == 403
    out_res = client.post(
        f"/api/v1/ml/predictions/{pred_uid}/actual-outcome",
        headers=ctrl_hdr,
        json={"actual_value": 15.0},
    )
    assert out_res.status_code == 200
    assert "abs_error" in out_res.json()["actual_error_json"]

    # Monitoring snapshot endpoint
    mon_res = client.get(f"/api/v1/ml/monitoring/{delay_uid}", headers=aud_hdr)
    assert mon_res.status_code == 200
    assert mon_res.json()["actual_outcome_count"] >= 1


def test_ml_train_all_forecast_and_compare_optimization_workflow(client: TestClient):
    """Tests training all 5 experiment models, promoting them, and comparing Baseline vs AI optimization."""
    admin_hdr = _login(client, "admin_01")

    all_res = client.post("/api/v1/ml/train-all-experiments", headers=admin_hdr, json={"seed": 42})
    assert all_res.status_code == 201
    models = all_res.json()
    assert len(models) == 5

    for m in models:
        client.post(f"/api/v1/ml/models/{m['model_uid']}/promote", headers=admin_hdr)

    comp_res = client.post(
        "/api/v1/ml/compare-optimization",
        headers=admin_hdr,
        json={
            "scenario_id": "SCEN-01",
            "solver_type": "OR_TOOLS_CP_SAT",
            "tasks": [
                {
                    "task_code": "COMP-TASK-01",
                    "title": "Compare Baseline vs AI Window",
                    "track_section_id": "SEC-NDLS-GZB-UP",
                    "requested_start_time": "06:00",
                    "duration_minutes": 180,
                    "priority": "High",
                }
            ],
        },
    )
    assert comp_res.status_code == 200
    data = comp_res.json()
    assert data["hard_constraints_preserved"] is True
    assert data["ai_assisted"]["ai_integration"]["used_ai_predictions"] is True
