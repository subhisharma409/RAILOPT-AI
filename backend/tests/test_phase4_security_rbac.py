"""Phase 4 Security, Malicious Input Handling & RBAC Authorization Tests."""

import os
import pytest
from fastapi.testclient import TestClient


def _login(client: TestClient, username: str) -> dict:
    pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
    res = client.post("/api/v1/auth/login", json={"username": username, "password": pwd})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_unauthenticated_access_rejected(client: TestClient):
    """All Phase 4 data-sources and datasets endpoints reject unauthenticated calls with 401."""
    assert client.get("/api/v1/data-sources").status_code == 401
    assert client.get("/api/v1/datasets").status_code == 401
    assert client.post("/api/v1/data-sources", json={}).status_code == 401
    assert client.post(
        "/api/v1/datasets/upload",
        files={"file": ("test.csv", b"a,b\n1,2", "text/csv")},
    ).status_code == 401


def test_rbac_role_permission_matrix(client: TestClient):
    """Verifies ADMIN, CONTROLLER, OPERATOR, and AUDITOR permissions explicitly."""
    admin_hdr = _login(client, "admin_01")
    ctrl_hdr = _login(client, "controller_01")
    op_hdr = _login(client, "operator_01")
    aud_hdr = _login(client, "auditor_01")

    # 1. DataSource creation: only ADMIN allowed
    ds_payload = {
        "source_identifier": "RBAC-SRC-01",
        "source_type": "CSV_UPLOAD",
        "name": "RBAC Test Source",
    }
    assert client.post("/api/v1/data-sources", headers=aud_hdr, json=ds_payload).status_code == 403
    assert client.post("/api/v1/data-sources", headers=op_hdr, json=ds_payload).status_code == 403
    assert client.post("/api/v1/data-sources", headers=ctrl_hdr, json=ds_payload).status_code == 403
    assert client.post("/api/v1/data-sources", headers=admin_hdr, json=ds_payload).status_code == 201

    # All 4 roles can GET data sources
    for hdr in (admin_hdr, ctrl_hdr, op_hdr, aud_hdr):
        assert client.get("/api/v1/data-sources", headers=hdr).status_code == 200

    # 2. Upload dataset: AUDITOR forbidden (403), OPERATOR allowed (201)
    valid_csv = (
        "train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction\n"
        "RB-101,RBAC Express,Express,NDLS,CNB,High,08:00,12:00,SEC-NDLS-GZB-UP,UP\n"
    ).encode("utf-8")

    assert client.post(
        "/api/v1/datasets/upload",
        headers=aud_hdr,
        files={"file": ("rbac.csv", valid_csv, "text/csv")},
    ).status_code == 403

    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("rbac.csv", valid_csv, "text/csv")},
        data={"name": "RBAC Uploaded Dataset", "dataset_category": "TRAIN_TIMETABLE"},
    )
    assert up_res.status_code == 201
    uid = up_res.json()["dataset_uid"]

    # 3. Approve / Reject / Import: OPERATOR and AUDITOR forbidden (403), CONTROLLER allowed (200)
    assert client.post(f"/api/v1/datasets/{uid}/approve", headers=op_hdr).status_code == 403
    assert client.post(f"/api/v1/datasets/{uid}/approve", headers=aud_hdr).status_code == 403
    assert client.post(f"/api/v1/datasets/{uid}/reject", headers=op_hdr, json={"reason": "test"}).status_code == 403

    assert client.post(f"/api/v1/datasets/{uid}/approve", headers=ctrl_hdr).status_code == 200
    assert client.post(
        f"/api/v1/datasets/{uid}/import",
        headers=op_hdr,
        json={"import_strategy": "CREATE_NEW_SCENARIO"},
    ).status_code == 403

    # Cleanup source with ADMIN
    assert client.delete("/api/v1/data-sources/RBAC-SRC-01", headers=ctrl_hdr).status_code == 403
    assert client.delete("/api/v1/data-sources/RBAC-SRC-01", headers=admin_hdr).status_code == 204


def test_malicious_filenames_invalid_types_and_oversized_uploads(client: TestClient):
    """Rejects path traversal, unsupported extensions, binary payloads, empty files, and >5 MB uploads."""
    op_hdr = _login(client, "operator_01")

    # Path traversal filename
    res_trav = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("../../etc/passwd.csv", b"a,b\n1,2", "text/csv")},
    )
    assert res_trav.status_code == 400
    assert "traversal" in res_trav.json()["error"]["message"].lower()

    # Disallowed script/executable extension
    res_ext = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("payload.py", b"import os; os.system('id')", "text/plain")},
    )
    assert res_ext.status_code == 400

    # Empty 0-byte file
    res_empty = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert res_empty.status_code == 400

    # Invalid UTF-8 binary file disguised as .csv
    res_bin = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("binary.csv", b"\xff\xfe\x00\x01\x80\x81", "text/csv")},
    )
    assert res_bin.status_code == 400

    # Oversized upload (> 5 MB)
    huge_payload = b"a,b\n" + (b"1,2\n" * 1_400_000)  # ~5.6 MB
    res_big = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("huge.csv", huge_payload, "text/csv")},
    )
    assert res_big.status_code == 400

    # Malformed JSON triggers graceful VALIDATION_FAILED without 500 error
    res_bad_json = client.post(
        "/api/v1/datasets/upload",
        headers=op_hdr,
        files={"file": ("broken.json", b"{not valid json", "application/json")},
    )
    assert res_bad_json.status_code == 201
    assert res_bad_json.json()["status"] == "VALIDATION_FAILED"
