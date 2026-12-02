"""Phase 5 Optimization API, RBAC, PostgreSQL Persistence & E2E Integration Tests."""

import os
import pytest
from fastapi.testclient import TestClient


def _login(client: TestClient, username: str) -> dict:
    pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
    res = client.post("/api/v1/auth/login", json={"username": username, "password": pwd})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_optimization_rbac_matrix_and_auth(client: TestClient):
    """Verifies strict RBAC across ADMIN, CONTROLLER, OPERATOR, AUDITOR and 401 unauthenticated."""
    assert client.get("/api/v1/optimization/config").status_code == 401
    assert client.get("/api/v1/optimization/runs").status_code == 401
    assert client.post("/api/v1/optimization/run", json={}).status_code == 401

    admin_hdr = _login(client, "admin_01")
    ctrl_hdr = _login(client, "controller_01")
    op_hdr = _login(client, "operator_01")
    aud_hdr = _login(client, "auditor_01")

    # Config PUT only allowed for ADMIN
    assert client.put("/api/v1/optimization/config", headers=aud_hdr, json={"w1_train_delay": 4.0}).status_code == 403
    assert client.put("/api/v1/optimization/config", headers=op_hdr, json={"w1_train_delay": 4.0}).status_code == 403
    assert client.put("/api/v1/optimization/config", headers=ctrl_hdr, json={"w1_train_delay": 4.0}).status_code == 403
    cfg_upd = client.put("/api/v1/optimization/config", headers=admin_hdr, json={"w1_train_delay": 4.0})
    assert cfg_upd.status_code == 200
    assert cfg_upd.json()["w1_train_delay"] == 4.0

    # Valid run request
    run_payload = {
        "scenario_id": "SCEN-01",
        "solver_type": "OR_TOOLS_CP_SAT",
        "tasks": [
            {
                "task_code": "RBAC-TASK-01",
                "title": "Rail Grinding Check",
                "track_section_id": "SEC-NDLS-GZB-UP",
                "requested_start_time": "06:00",
                "duration_minutes": 180,
                "priority": "High",
            }
        ],
    }

    # AUDITOR forbidden to run solver
    assert client.post("/api/v1/optimization/run", headers=aud_hdr, json=run_payload).status_code == 403

    # OPERATOR allowed to run solver, but forbidden to record review
    op_run = client.post("/api/v1/optimization/run", headers=op_hdr, json=run_payload)
    assert op_run.status_code == 201
    run_uid = op_run.json()["run_uid"]
    sel_cand = op_run.json()["selected_candidate_uid"]

    assert client.post(
        f"/api/v1/optimization/runs/{run_uid}/review",
        headers=op_hdr,
        json={"selected_candidate_uid": sel_cand, "review_status": "SELECTED_FOR_REVIEW"},
    ).status_code == 403
    assert client.post(
        f"/api/v1/optimization/runs/{run_uid}/review",
        headers=aud_hdr,
        json={"selected_candidate_uid": sel_cand, "review_status": "SELECTED_FOR_REVIEW"},
    ).status_code == 403

    # CONTROLLER allowed to review
    rev = client.post(
        f"/api/v1/optimization/runs/{run_uid}/review",
        headers=ctrl_hdr,
        json={"selected_candidate_uid": sel_cand, "review_status": "SELECTED_FOR_REVIEW", "review_notes": "Controller approved preview"},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "SELECTED_FOR_REVIEW"


def test_end_to_end_optimization_persistence_and_schedule_isolation(client: TestClient):
    """Runs OR-Tools CP-SAT optimization, verifies baseline vs optimized comparison, persistence, and non-mutation of trains/blocks."""
    ctrl_hdr = _login(client, "controller_01")

    trains_before = client.get("/api/v1/trains?scenario_id=SCEN-01").json()
    blocks_before = client.get("/api/v1/maintenance-blocks").json()

    req_payload = {
        "scenario_id": "SCEN-01",
        "solver_type": "OR_TOOLS_CP_SAT",
        "tasks": [
            {
                "task_code": "E2E-BLK-01",
                "title": "Deep Ballast Screening",
                "track_section_id": "SEC-NDLS-GZB-UP",
                "requested_start_time": "06:00",
                "duration_minutes": 180,
                "priority": "High",
            }
        ],
    }

    res = client.post("/api/v1/optimization/run", headers=ctrl_hdr, json=req_payload)
    assert res.status_code == 201, res.text
    detail = res.json()
    run_uid = detail["run_uid"]
    assert detail["solver_name"] == "OR-Tools CP-SAT"
    assert detail["solver_status"] == "OPTIMAL"
    assert "SIMULATED SCHEDULING PREVIEW" in detail["safety_disclaimer"]
    assert len(detail["candidates"]) >= 2
    assert detail["comparison_json"]["optimized_feasible"] is True
    assert detail["comparison_json"]["baseline_delay_minutes"] > detail["comparison_json"]["optimized_delay_minutes"]

    # Retrieve persisted run from DB via GET
    fetched = client.get(f"/api/v1/optimization/runs/{run_uid}", headers=ctrl_hdr)
    assert fetched.status_code == 200
    assert fetched.json()["run_uid"] == run_uid
    assert fetched.json()["selected_candidate_uid"] == detail["selected_candidate_uid"]

    # Verify trains and maintenance blocks were NOT automatically modified
    trains_after = client.get("/api/v1/trains?scenario_id=SCEN-01").json()
    blocks_after = client.get("/api/v1/maintenance-blocks").json()
    assert len(trains_before) == len(trains_after)
    assert len(blocks_before) == len(blocks_after)


def test_optimization_rejects_failed_phase4_dataset_and_handles_infeasible(client: TestClient):
    """Rejects optimization referencing VALIDATION_FAILED Phase 4 dataset, and reports INFEASIBLE honestly."""
    ctrl_hdr = _login(client, "controller_01")

    # Upload an invalid Phase 4 CSV
    bad_csv = (
        "train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction\n"
        "BAD-1,Bad Train,Express,NDLS,NDLS,High,99:99,10:00,UNKNOWN-SEC,UP\n"
    ).encode("utf-8")
    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=ctrl_hdr,
        files={"file": ("invalid_opt_input.csv", bad_csv, "text/csv")},
        data={"name": "Rejected For Optimization", "dataset_category": "TRAIN_TIMETABLE"},
    )
    assert up_res.status_code == 201
    bad_uid = up_res.json()["dataset_uid"]
    assert up_res.json()["validation_status"] == "FAILED"

    # Attempt to optimize referencing rejected/failed dataset -> 400 Bad Request
    opt_bad = client.post(
        "/api/v1/optimization/run",
        headers=ctrl_hdr,
        json={
            "scenario_id": "SCEN-01",
            "dataset_uid": bad_uid,
            "tasks": [
                {
                    "task_code": "BAD-DS-TASK",
                    "title": "Blocked Data Task",
                    "track_section_id": "SEC-NDLS-GZB-UP",
                    "requested_start_time": "01:00",
                    "duration_minutes": 120,
                    "priority": "High",
                }
            ],
        },
    )
    assert opt_bad.status_code == 400
    assert "unvalidated or rejected dataset" in opt_bad.json()["error"]["message"].lower()

    # Infeasible optimization request -> returns INFEASIBLE cleanly
    opt_inf = client.post(
        "/api/v1/optimization/run",
        headers=ctrl_hdr,
        json={
            "scenario_id": "SCEN-01",
            "horizon_start_time": "06:00",
            "horizon_end_time": "10:00",
            "avoid_high_priority_trains": True,
            "tasks": [
                {
                    "task_code": "INF-API-01",
                    "title": "Impossible Peak Window",
                    "track_section_id": "SEC-NDLS-GZB-UP",
                    "requested_start_time": "06:30",
                    "duration_minutes": 180,
                    "priority": "High",
                }
            ],
        },
    )
    assert opt_inf.status_code == 201
    inf_data = opt_inf.json()
    assert inf_data["solver_status"] == "INFEASIBLE"
    assert inf_data["selected_candidate_uid"] is None
    assert inf_data["comparison_json"]["optimized_feasible"] is False
