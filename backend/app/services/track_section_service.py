"""Track section and corridor topology service."""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.schemas.track_section import TrackSectionResponse, StationResponse

STATIC_TRACK_SECTIONS: List[Dict[str, Any]] = [
    {
        "id": "SEC-NDLS-GZB-UP",
        "name": "New Delhi - Ghaziabad Up Main",
        "code": "NDLS-GZB-UP",
        "origin": "NDLS",
        "destination": "GZB",
        "direction": "UP",
        "length_km": 25.4,
        "speed_limit_kmph": 130,
        "has_ohe": True,
        "electrification_status": "25kV AC",
        "loop_lines_available": ["LOOP-GZB-01", "LOOP-GZB-02"],
        "max_axle_load_tonnes": 22.82,
        "is_blocked": False,
    },
    {
        "id": "SEC-NDLS-GZB-DN",
        "name": "Ghaziabad - New Delhi Down Main",
        "code": "NDLS-GZB-DN",
        "origin": "GZB",
        "destination": "NDLS",
        "direction": "DN",
        "length_km": 25.4,
        "speed_limit_kmph": 130,
        "has_ohe": True,
        "electrification_status": "25kV AC",
        "loop_lines_available": ["LOOP-NDLS-01"],
        "max_axle_load_tonnes": 22.82,
        "is_blocked": False,
    },
    {
        "id": "SEC-GZB-CNB-UP",
        "name": "Ghaziabad - Kanpur Up Main",
        "code": "GZB-CNB-UP",
        "origin": "GZB",
        "destination": "CNB",
        "direction": "UP",
        "length_km": 412.0,
        "speed_limit_kmph": 160,
        "has_ohe": True,
        "electrification_status": "25kV AC",
        "loop_lines_available": ["LOOP-ALJN-01", "LOOP-TDL-01", "LOOP-CNB-01"],
        "max_axle_load_tonnes": 25.0,
        "is_blocked": False,
    },
    {
        "id": "SEC-GZB-CNB-DN",
        "name": "Kanpur - Ghaziabad Down Main",
        "code": "GZB-CNB-DN",
        "origin": "CNB",
        "destination": "GZB",
        "direction": "DN",
        "length_km": 412.0,
        "speed_limit_kmph": 160,
        "has_ohe": True,
        "electrification_status": "25kV AC",
        "loop_lines_available": ["LOOP-CNB-02", "LOOP-TDL-02", "LOOP-ALJN-02"],
        "max_axle_load_tonnes": 25.0,
        "is_blocked": False,
    },
    {
        "id": "SEC-GZB-YARD-LOOP",
        "name": "Ghaziabad Freight Yard Loop Line",
        "code": "GZB-LOOP-01",
        "origin": "GZB",
        "destination": "GZB",
        "direction": "BOTH",
        "length_km": 4.8,
        "speed_limit_kmph": 30,
        "has_ohe": True,
        "electrification_status": "25kV AC",
        "loop_lines_available": [],
        "max_axle_load_tonnes": 25.0,
        "is_blocked": False,
    },
]

STATIC_STATIONS: List[Dict[str, Any]] = [
    {"code": "NDLS", "name": "New Delhi", "junction": True, "division": "Delhi (DLI)"},
    {"code": "GZB", "name": "Ghaziabad Jn", "junction": True, "division": "Delhi (DLI)"},
    {"code": "ALJN", "name": "Aligarh Jn", "junction": True, "division": "Prayagraj (PRYJ)"},
    {"code": "TDL", "name": "Tundla Jn", "junction": True, "division": "Prayagraj (PRYJ)"},
    {"code": "ETW", "name": "Etawah Jn", "junction": True, "division": "Prayagraj (PRYJ)"},
    {"code": "CNB", "name": "Kanpur Central", "junction": True, "division": "Prayagraj (PRYJ)"},
]


class TrackSectionService:
    @staticmethod
    def list_track_sections(db: Optional[Session] = None) -> List[TrackSectionResponse]:
        return [TrackSectionResponse(**sec) for sec in STATIC_TRACK_SECTIONS]

    @staticmethod
    def get_track_section_by_id(section_id: str, db: Optional[Session] = None) -> Optional[TrackSectionResponse]:
        for sec in STATIC_TRACK_SECTIONS:
            if sec["id"] == section_id:
                return TrackSectionResponse(**sec)
        return None

    @staticmethod
    def list_stations(db: Optional[Session] = None) -> List[StationResponse]:
        return [StationResponse(**st) for st in STATIC_STATIONS]


track_section_service = TrackSectionService()
