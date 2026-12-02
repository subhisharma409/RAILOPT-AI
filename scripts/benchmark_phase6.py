"""Live End-to-End Phase 6 Benchmark Script against FastAPI (port 8000) & PostgreSQL 18 (port 5433)."""

import json
import os
import sys
import httpx

BASE_URL = "http://127.0.0.1:8000/api/v1"


def main():
    pwd = os.getenv("RAILOPT_DEMO_PASSWORD", "railopt123")
    with httpx.Client(timeout=60.0) as client:
        login = client.post(f"{BASE_URL}/auth/login", json={"username": "admin_01", "password": pwd})
        login.raise_for_status()
        hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

        suf = client.get(f"{BASE_URL}/ml/data-sufficiency", headers=hdr).json()
        trained = client.post(f"{BASE_URL}/ml/train-all-experiments", headers=hdr, json={"seed": 42}).json()

        promoted = {}
        for m in trained:
            p = client.post(f"{BASE_URL}/ml/models/{m['model_uid']}/promote", headers=hdr).json()
            promoted[p["task_type"]] = {
                "model_uid": p["model_uid"],
                "algorithm": p["algorithm_name"],
                "status": p["status"],
                "metrics": p["metrics_json"],
                "baseline_metrics": p["baseline_metrics_json"],
                "comparison": p["comparison_summary_json"],
                "top_features": p["feature_importance_json"][:3],
            }

        delay_pred = client.post(
            f"{BASE_URL}/ml/predict/train-delay",
            headers=hdr,
            json={
                "train_number": "12001",
                "category": "Express",
                "priority": "High",
                "track_section": "SEC-NDLS-GZB-UP",
                "departure_time": "08:00",
                "arrival_time": "12:30",
                "prior_hour_density": 4,
                "active_maintenance_overlap": 1,
            },
        ).json()

        # Record 1 outcome and evaluate drift monitoring on TRAIN_DELAY
        client.post(
            f"{BASE_URL}/ml/predictions/{delay_pred['prediction_uid']}/actual-outcome",
            headers=hdr,
            json={"actual_value": 21.5},
        ).raise_for_status()

        # Score SCEN-01 trains and check monitoring
        scen_pred = client.post(
            f"{BASE_URL}/ml/predict/scenario-delays",
            headers=hdr,
            json={"scenario_code": "SCEN-01", "active_maintenance_overlap": 1},
        ).json()

        density_fc = client.post(
            f"{BASE_URL}/ml/predict/traffic-density",
            headers=hdr,
            json={"track_section": "SEC-NDLS-GZB-UP", "start_hour": 6, "horizon_hours": 6},
        ).json()

        impact_fc = client.post(
            f"{BASE_URL}/ml/predict/maintenance-impact",
            headers=hdr,
            json={
                "track_section_id": "SEC-NDLS-GZB-UP",
                "start_hour": 8,
                "duration_minutes": 180,
                "scheduled_trains_in_window": 4,
                "high_priority_trains_in_window": 2,
            },
        ).json()

        anomalies = client.post(f"{BASE_URL}/ml/anomalies/detect", headers=hdr, json={}).json()
        indicators = client.get(f"{BASE_URL}/ml/predictive-maintenance/indicators", headers=hdr).json()

        delay_model_uid = promoted["TRAIN_DELAY"]["model_uid"]
        monitoring = client.get(f"{BASE_URL}/ml/monitoring/{delay_model_uid}", headers=hdr).json()

        comparison = client.post(
            f"{BASE_URL}/ml/compare-optimization",
            headers=hdr,
            json={
                "scenario_id": "SCEN-01",
                "solver_type": "OR_TOOLS_CP_SAT",
                "tasks": [
                    {
                        "task_code": "BENCH-TASK-01",
                        "title": "Benchmark Baseline vs AI",
                        "track_section_id": "SEC-NDLS-GZB-UP",
                        "requested_start_time": "06:00",
                        "duration_minutes": 180,
                        "priority": "High",
                    }
                ],
            },
        ).json()

        summary = {
            "database_counts": suf["database_counts"],
            "models_promoted": promoted,
            "sample_train_delay": {
                "prediction_uid": delay_pred["prediction_uid"],
                "predicted_delay_minutes": delay_pred["predicted_delay_minutes"],
                "uncertainty": delay_pred["uncertainty"],
                "disruption_risk": delay_pred["disruption_risk"]["predicted_class"] if delay_pred.get("disruption_risk") else None,
            },
            "scenario_trains_scored": scen_pred["train_count"],
            "density_horizon_points": len(density_fc["horizon"]),
            "maintenance_impact_sample": {
                "predicted_delay": impact_fc["predicted_cumulative_delay_minutes"],
                "uncertainty": impact_fc["uncertainty"],
            },
            "anomaly_probe": {
                "checked": anomalies["total_checked"],
                "anomalies_flagged": anomalies["anomaly_count"],
            },
            "predictive_maintenance": {
                "status": indicators["status"],
                "failure_prediction_supported": indicators["failure_prediction_supported"],
                "sections_evaluated": len(indicators["section_indicators"]),
            },
            "monitoring_snapshot": {
                "drift_status": monitoring["drift_status"],
                "prediction_count": monitoring["prediction_count"],
                "actual_outcome_count": monitoring["actual_outcome_count"],
                "post_hoc_metrics": monitoring["post_hoc_metrics_json"],
            },
            "optimization_comparison": comparison,
        }
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
