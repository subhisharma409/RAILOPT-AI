"""Phase 4 End-to-End Ingestion, Normalization, Validation, Quality & Workflow Integration Tests."""

import json
import os
import pytest
from fastapi.testclient import TestClient


def _login(client: TestClient, username: str) -> dict:
    pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
    res = client.post("/api/v1/auth/login", json={"username": username, "password": pwd})
    assert res.status_code == 200, f"Login failed for {username}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_csv_ingestion_end_to_end_and_scheduling_integration(client: TestClient):
    """Uploads valid CSV with heterogeneous aliases, normalizes, validates, approves, imports into new scenario, and evaluates scheduling."""
    headers = _login(client, "controller_01")

    csv_content = (
        "train_no,service_name,type,from_station,to_station,prio,dept_time,arr_time,section_code,dir\n"
        "12951,Mumbai Rajdhani,RAJDHANI,New Delhi,Kanpur Central,P1,0600,10.30,NDLS-GZB-UP,u\n"
        "FR-777,Steel Coil Express,GOODS,GZB,CNB,3,23:00,03:30,SEC-GZB-CNB-UP,up\n"
    ).encode("utf-8")

    upload_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("corridor_update.csv", csv_content, "text/csv")},
        data={
            "name": "Phase 4 CSV Timetable",
            "dataset_category": "TRAIN_TIMETABLE",
            "version": "1.0",
            "data_source_identifier": "SYNTH-CORRIDOR-NR-01",
        },
    )
    assert upload_res.status_code == 201, upload_res.text
    ds = upload_res.json()
    uid = ds["dataset_uid"]
    assert ds["status"] == "AWAITING_REVIEW"
    assert ds["validation_status"] == "PASSED"
    assert ds["record_count"] == 2
    assert ds["valid_record_count"] == 2
    assert ds["invalid_record_count"] == 0
    assert ds["quality_score"] == 100.0

    # Check Preview & Canonical Normalization
    prev_res = client.get(f"/api/v1/datasets/{uid}/preview", headers=headers)
    assert prev_res.status_code == 200
    prev = prev_res.json()
    assert prev["can_approve"] is True
    assert prev["field_mappings"]["train_no"] == "train_number"
    row1 = prev["rows"][0]["normalized_data"]
    assert row1["train_number"] == "12951"
    assert row1["category"] == "Express"
    assert row1["origin"] == "NDLS"
    assert row1["destination"] == "CNB"
    assert row1["priority"] == "High"
    assert row1["departure_time"] == "06:00"
    assert row1["arrival_time"] == "10:30"
    assert row1["track_section"] == "SEC-NDLS-GZB-UP"
    assert row1["direction"] == "UP"

    # Approve Dataset
    app_res = client.post(f"/api/v1/datasets/{uid}/approve", headers=headers, json={"notes": "Approved for sim"})
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"

    # Import into New Scenario
    imp_res = client.post(
        f"/api/v1/datasets/{uid}/import",
        headers=headers,
        json={
            "import_strategy": "CREATE_NEW_SCENARIO",
            "new_scenario_name": "Imported CSV Corridor Scenario",
            "corridor_name": "Northern Corridor (NDLS - CNB)",
        },
    )
    assert imp_res.status_code == 200, imp_res.text
    imp_data = imp_res.json()
    assert imp_data["status"] == "IMPORTED"
    assert imp_data["imported_record_count"] == 2
    new_scen_id = imp_data["target_scenario_id"]
    assert new_scen_id is not None

    # Verify imported trains exist via Phase 3 Scenario & Train APIs
    trains_res = client.get(f"/api/v1/trains?scenario_id={new_scen_id}")
    assert trains_res.status_code == 200
    trains = trains_res.json()
    assert len(trains) == 2
    assert {t["train_number"] for t in trains} == {"12951", "FR-777"}

    # Verify imported scenario works in Scheduling Evaluation endpoint
    eval_res = client.post(
        "/api/v1/scheduling/evaluate",
        json={
            "scenario_id": new_scen_id,
            "block_draft": {
                "title": "Test Block on Imported Timetable",
                "track_section_id": "SEC-NDLS-GZB-UP",
                "direction": "UP",
                "maintenance_type": "Ballast Tamping",
                "start_time": "06:30",
                "end_time": "09:30",
                "requested_duration_minutes": 180,
                "priority": "High",
            },
        },
    )
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert any(t["train_number"] == "12951" for t in eval_data["impacted_trains"])

    # Verify provenance history
    hist_res = client.get(f"/api/v1/datasets/{uid}/history", headers=headers)
    assert hist_res.status_code == 200
    actions = [h["action"] for h in hist_res.json()]
    assert "UPLOAD" in actions
    assert "VALIDATE" in actions
    assert "APPROVE" in actions
    assert "IMPORT" in actions


def test_json_ingestion_merge_and_duplicate_fingerprint_guard(client: TestClient):
    """Tests JSON scenario bundle ingestion, duplicate SHA-256 version guard, and IMPORT_INTO_SCENARIO."""
    headers = _login(client, "controller_01")

    json_payload = json.dumps({
        "name": "JSON Special Timetable",
        "trains": [
            {
                "train_number": "JS-501",
                "train_name": "JSON Inspection Special",
                "category": "Special",
                "origin": "NDLS",
                "destination": "GZB",
                "priority": "Medium",
                "departure_time": "11:00",
                "arrival_time": "12:15",
                "track_section": "SEC-NDLS-GZB-UP",
                "direction": "UP",
            }
        ],
    }).encode("utf-8")

    res1 = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("specials.json", json_payload, "application/json")},
        data={"name": "JSON Specials", "dataset_category": "TRAIN_TIMETABLE", "version": "1.0"},
    )
    assert res1.status_code == 201
    uid = res1.json()["dataset_uid"]

    # Duplicate upload with identical content and version must return 409 Conflict
    dup_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("specials.json", json_payload, "application/json")},
        data={"name": "JSON Specials", "dataset_category": "TRAIN_TIMETABLE", "version": "1.0"},
    )
    assert dup_res.status_code == 409

    # Uploading with incremented version 1.1 succeeds
    rev_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("specials.json", json_payload, "application/json")},
        data={"name": "JSON Specials", "dataset_category": "TRAIN_TIMETABLE", "version": "1.1"},
    )
    assert rev_res.status_code == 201

    # Approve and import into SCEN-03
    assert client.post(f"/api/v1/datasets/{uid}/approve", headers=headers).status_code == 200
    imp_res = client.post(
        f"/api/v1/datasets/{uid}/import",
        headers=headers,
        json={"import_strategy": "IMPORT_INTO_SCENARIO", "target_scenario_id": "SCEN-03"},
    )
    assert imp_res.status_code == 200
    assert imp_res.json()["imported_record_count"] == 1

    # Verify JS-501 is now in SCEN-03
    trains_res = client.get("/api/v1/trains?scenario_id=SCEN-03")
    assert any(t["train_number"] == "JS-501" for t in trains_res.json())


def test_invalid_dataset_blocks_approval_and_computes_quality_metrics(client: TestClient):
    """Confirms invalid records generate granular errors, lower quality scores, and block approval."""
    headers = _login(client, "controller_01")

    bad_csv = (
        "train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction\n"
        "12001,Duplicate One,Express,NDLS,NDLS,High,99:99,10:00,UNKNOWN-SEC,UP\n"
        "12001,Duplicate Two,Express,NDLS,CNB,High,06:00,10:00,SEC-NDLS-GZB-UP,UP\n"
    ).encode("utf-8")

    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("bad_trains.csv", bad_csv, "text/csv")},
        data={"name": "Corrupt Timetable", "dataset_category": "TRAIN_TIMETABLE", "version": "1.0"},
    )
    assert up_res.status_code == 201
    ds = up_res.json()
    uid = ds["dataset_uid"]
    assert ds["status"] == "VALIDATION_FAILED"
    assert ds["validation_status"] == "FAILED"
    assert ds["invalid_record_count"] == 2
    assert ds["duplicate_record_count"] == 1
    assert ds["quality_score"] < 80.0

    # Validation report must include granular errors
    val_res = client.get(f"/api/v1/datasets/{uid}/validation", headers=headers)
    assert val_res.status_code == 200
    report = val_res.json()
    assert report["can_approve"] is False
    rule_ids = {i["rule_id"] for i in report["issues"]}
    assert "STRUCT-TRN-03" in rule_ids  # Invalid 99:99 departure_time
    assert "DOM-TRN-03" in rule_ids     # Identical origin & destination
    assert "REF-TRN-06" in rule_ids     # Unknown track section
    assert "DOM-TRN-01" in rule_ids     # Duplicate train_number

    # Attempting to approve MUST fail with 422
    app_res = client.post(f"/api/v1/datasets/{uid}/approve", headers=headers)
    assert app_res.status_code == 422

    # Attempting to reject works cleanly
    rej_res = client.post(
        f"/api/v1/datasets/{uid}/reject",
        headers=headers,
        json={"reason": "Contains duplicate train numbers and unknown track section"},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "REJECTED"


def test_transactional_rollback_on_conflict_strategy(client: TestClient):
    """Tests that REJECT_CONFLICTS rolls back the entire batch atomically without partial writes."""
    headers = _login(client, "controller_01")

    # 12001 already exists in SCEN-01; NEW-9001 does not
    csv_data = (
        "train_number,train_name,category,origin,destination,priority,departure_time,arrival_time,track_section,direction\n"
        "NEW-9001,Clean Train First,Express,NDLS,CNB,High,07:00,11:00,SEC-NDLS-GZB-UP,UP\n"
        "12001,Conflicting Train,Express,NDLS,CNB,High,06:00,10:30,SEC-NDLS-GZB-UP,UP\n"
    ).encode("utf-8")

    up_res = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("conflict_batch.csv", csv_data, "text/csv")},
        data={
            "name": "Conflict Rollback Test",
            "dataset_category": "TRAIN_TIMETABLE",
            "version": "1.0",
            "target_scenario_id": "SCEN-01",
        },
    )
    assert up_res.status_code == 201
    uid = up_res.json()["dataset_uid"]
    assert client.post(f"/api/v1/datasets/{uid}/approve", headers=headers).status_code == 200

    imp_res = client.post(
        f"/api/v1/datasets/{uid}/import",
        headers=headers,
        json={"import_strategy": "REJECT_CONFLICTS", "target_scenario_id": "SCEN-01"},
    )
    assert imp_res.status_code == 409

    # Verify NEW-9001 was NOT partially persisted into SCEN-01
    trains_res = client.get("/api/v1/trains?scenario_id=SCEN-01")
    assert not any(t["train_number"] == "NEW-9001" for t in trains_res.json())

    # Verify ROLLBACK logged in history
    hist_res = client.get(f"/api/v1/datasets/{uid}/history", headers=headers)
    assert any(h["action"] == "ROLLBACK" and h["status"] == "ROLLED_BACK" for h in hist_res.json())


def test_stations_and_maintenance_blocks_ingestion(client: TestClient):
    """Tests importing STATIONS and MAINTENANCE_BLOCKS datasets into live workflows."""
    headers = _login(client, "controller_01")

    stations_csv = (
        "code,name,zone,division,number_of_platforms\n"
        "KRJ,Khurja Junction,NR,Prayagraj (PRYJ),4\n"
    ).encode("utf-8")

    st_up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("stations.csv", stations_csv, "text/csv")},
        data={"name": "Extra Stations", "dataset_category": "STATIONS", "version": "1.0"},
    )
    assert st_up.status_code == 201
    st_uid = st_up.json()["dataset_uid"]
    assert client.post(f"/api/v1/datasets/{st_uid}/approve", headers=headers).status_code == 200
    st_imp = client.post(
        f"/api/v1/datasets/{st_uid}/import",
        headers=headers,
        json={"import_strategy": "IMPORT_INTO_SCENARIO"},
    )
    assert st_imp.status_code == 200
    assert st_imp.json()["imported_record_count"] == 1

    # Verify KRJ appears in /track-sections/stations/all
    stations_res = client.get("/api/v1/track-sections/stations/all")
    assert any(s["code"] == "KRJ" for s in stations_res.json())

    # Maintenance blocks ingestion
    blk_json = json.dumps([
        {
            "block_code": "BLK-ING-01",
            "title": "Ingested Ultrasonic Rail Test",
            "track_section_id": "SEC-NDLS-GZB-UP",
            "direction": "UP",
            "maintenance_type": "Rail Grinding",
            "start_time": "23:30",
            "end_time": "03:00",
            "priority": "High",
        }
    ]).encode("utf-8")

    blk_up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("blocks.json", blk_json, "application/json")},
        data={"name": "Ingested Blocks", "dataset_category": "MAINTENANCE_BLOCKS", "version": "1.0"},
    )
    assert blk_up.status_code == 201
    blk_uid = blk_up.json()["dataset_uid"]
    assert client.post(f"/api/v1/datasets/{blk_uid}/approve", headers=headers).status_code == 200
    blk_imp = client.post(
        f"/api/v1/datasets/{blk_uid}/import",
        headers=headers,
        json={"import_strategy": "IMPORT_INTO_SCENARIO"},
    )
    assert blk_imp.status_code == 200
    assert blk_imp.json()["imported_record_count"] == 1

    blocks_list = client.get("/api/v1/maintenance-blocks").json()
    assert any(b["block_code"] == "BLK-ING-01" for b in blocks_list)
