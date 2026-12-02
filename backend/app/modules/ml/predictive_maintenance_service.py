"""Predictive Maintenance & Asset Health Feasibility & Heuristic Indicator Service.

Explicitly enforces Phase 6 scientific honesty: failure prediction is NOT supported
because no historical failure logs, ultrasonic flaw tests, or asset telemetry exist
in PostgreSQL. Computes transparent HEURISTIC INDICATORS from actual database blocks.
"""

from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.optimization_run import OptimizationRun
from backend.app.services.track_section_service import STATIC_TRACK_SECTIONS


def compute_predictive_maintenance_indicators(db: Session) -> Dict[str, Any]:
    """Evaluates PostgreSQL maintenance blocks to emit heuristic section intensity indicators."""
    blocks: List[MaintenanceBlock] = db.query(MaintenanceBlock).all()
    opt_runs_count: int = db.query(OptimizationRun).count()

    # Known section baseline lookup
    sec_stats: Dict[str, Dict[str, Any]] = {
        sec["id"]: {
            "section_code": sec["id"],
            "section_name": sec.get("name", sec["id"]),
            "total_blocks_requested": 0,
            "total_requested_minutes": 0,
            "high_priority_blocks": 0,
            "maintenance_types": set(),
        }
        for sec in STATIC_TRACK_SECTIONS
    }

    for b in blocks:
        code = b.track_section_id or "SEC-NDLS-GZB-UP"
        if code not in sec_stats:
            sec_stats[code] = {
                "section_code": code,
                "section_name": code,
                "total_blocks_requested": 0,
                "total_requested_minutes": 0,
                "high_priority_blocks": 0,
                "maintenance_types": set(),
            }
        entry = sec_stats[code]
        entry["total_blocks_requested"] += 1
        entry["total_requested_minutes"] += int(b.requested_duration_minutes or 0)
        if str(b.priority).lower() == "high":
            entry["high_priority_blocks"] += 1
        entry["maintenance_types"].add(b.maintenance_type)

    indicators: List[Dict[str, Any]] = []
    for code, entry in sec_stats.items():
        cnt = entry["total_blocks_requested"]
        mins = entry["total_requested_minutes"]
        hp = entry["high_priority_blocks"]
        # Heuristic intensity score (strictly descriptive, NOT equipment failure probability)
        score = min(100, cnt * 25 + (mins // 60) * 10 + hp * 15)
        level = "HIGH_INTENSITY" if score >= 50 else ("MODERATE_INTENSITY" if score >= 20 else "LOW_BASELINE")
        indicators.append(
            {
                "section_code": code,
                "section_name": entry["section_name"],
                "total_blocks_requested": cnt,
                "total_requested_minutes": mins,
                "high_priority_blocks": hp,
                "distinct_maintenance_types": sorted(entry["maintenance_types"]),
                "heuristic_intensity_score": score,
                "intensity_level": level,
                "classification_badge": "HEURISTIC INDICATOR",
                "disclaimer": "Heuristic block-frequency indicator ONLY; NOT an asset failure probability.",
            }
        )

    indicators.sort(key=lambda x: x["heuristic_intensity_score"], reverse=True)

    return {
        "failure_prediction_supported": False,
        "status": "INSUFFICIENT_DATA",
        "classification_badge": "HEURISTIC INDICATOR",
        "missing_data_requirements": [
            "Historical component breakdown / rail fracture / signal failure incident logs",
            "Ultrasonic Rail Flaw Detection (USFD) inspection records",
            "Track geometry / axle-box / wayside IoT vibration telemetry",
        ],
        "database_evidence": {
            "maintenance_block_drafts": len(blocks),
            "optimization_runs": opt_runs_count,
            "asset_failure_records": 0,
        },
        "section_indicators": indicators,
    }
