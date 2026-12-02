"""Canonical Railway Data Normalization Service.

Maps heterogeneous CSV/JSON column headers and domain representations into
RailOpt AI's canonical internal schemas while retaining raw values for traceability.
"""

import re
from typing import Any, Dict, List, Optional, Tuple
from backend.app.services.track_section_service import STATIC_STATIONS, STATIC_TRACK_SECTIONS

# Explicit column/field alias mapping per canonical field
FIELD_ALIASES: Dict[str, List[str]] = {
    # Train fields
    "train_number": ["train_number", "train_no", "trainno", "train_id", "number", "service_no"],
    "train_name": ["train_name", "name", "service_name", "train_title"],
    "category": ["category", "train_category", "type", "train_type", "class"],
    "origin": ["origin", "source", "from", "from_station", "origin_station", "start_station"],
    "destination": ["destination", "dest", "to", "to_station", "destination_station", "end_station"],
    "priority": ["priority", "prio", "train_priority", "importance"],
    "departure_time": ["departure_time", "dep_time", "dept_time", "dep", "departure", "start_time"],
    "arrival_time": ["arrival_time", "arr_time", "arr", "arrival", "end_time"],
    "track_section": ["track_section", "track_section_id", "section", "section_code", "sec", "corridor_section"],
    "direction": ["direction", "dir", "line_direction"],
    "status": ["status", "train_status", "operational_status"],
    # Station fields
    "code": ["code", "station_code", "stn_code", "id"],
    "name": ["name", "station_name", "title", "section_name"],
    "zone": ["zone", "railway_zone"],
    "division": ["division", "div"],
    "number_of_platforms": ["number_of_platforms", "platforms", "platform_count"],
    "latitude": ["latitude", "lat"],
    "longitude": ["longitude", "lon", "lng"],
    # Track section fields
    "section_code": ["section_code", "code", "track_section_id", "id"],
    "start_station_code": ["start_station_code", "start_station", "origin", "from_station"],
    "end_station_code": ["end_station_code", "end_station", "destination", "to_station"],
    "length_km": ["length_km", "length", "distance_km", "km"],
    "line_type": ["line_type", "type"],
    "electrification_type": ["electrification_type", "electrification", "traction"],
    "max_permissible_speed_kmh": ["max_permissible_speed_kmh", "speed_limit", "speed_limit_kmph", "max_speed"],
    # Maintenance block fields
    "block_code": ["block_code", "code", "id", "request_id"],
    "title": ["title", "block_title", "name", "work_title"],
    "corridor_name": ["corridor_name", "corridor"],
    "track_section_id": ["track_section_id", "track_section", "section_code", "section"],
    "maintenance_type": ["maintenance_type", "work_type", "category", "type"],
    "start_time": ["start_time", "begin_time", "from_time"],
    "end_time": ["end_time", "finish_time", "to_time"],
    "requested_duration_minutes": ["requested_duration_minutes", "duration_minutes", "duration"],
    "preferred_alternative": ["preferred_alternative", "loop_line", "alternative_track"],
    "description": ["description", "desc", "details"],
    "notes": ["notes", "remarks", "comment"],
}

CATEGORY_FIELDS: Dict[str, List[str]] = {
    "TRAIN_TIMETABLE": [
        "train_number", "train_name", "category", "origin", "destination",
        "priority", "departure_time", "arrival_time", "track_section", "direction", "status",
    ],
    "STATIONS": [
        "code", "name", "zone", "division", "number_of_platforms", "latitude", "longitude",
    ],
    "TRACK_SECTIONS": [
        "section_code", "name", "start_station_code", "end_station_code",
        "length_km", "line_type", "electrification_type", "max_permissible_speed_kmh",
    ],
    "MAINTENANCE_BLOCKS": [
        "block_code", "title", "corridor_name", "track_section_id", "direction",
        "maintenance_type", "start_time", "end_time", "requested_duration_minutes",
        "priority", "preferred_alternative", "description", "notes",
    ],
}

# Unambiguous station name -> canonical code map
KNOWN_STATION_NAME_MAP: Dict[str, str] = {
    "new delhi": "NDLS",
    "new delhi junction": "NDLS",
    "ndls": "NDLS",
    "ghaziabad": "GZB",
    "ghaziabad jn": "GZB",
    "ghaziabad junction": "GZB",
    "gzb": "GZB",
    "aligarh": "ALJN",
    "aligarh jn": "ALJN",
    "aligarh junction": "ALJN",
    "aljn": "ALJN",
    "tundla": "TDL",
    "tundla jn": "TDL",
    "tundla junction": "TDL",
    "tdl": "TDL",
    "etawah": "ETW",
    "etawah jn": "ETW",
    "etawah junction": "ETW",
    "etw": "ETW",
    "kanpur": "CNB",
    "kanpur central": "CNB",
    "cnb": "CNB",
}
for st in STATIC_STATIONS:
    KNOWN_STATION_NAME_MAP[st["code"].lower()] = st["code"]
    KNOWN_STATION_NAME_MAP[st["name"].lower()] = st["code"]

KNOWN_TRACK_SECTION_CODE_MAP: Dict[str, str] = {}
for sec in STATIC_TRACK_SECTIONS:
    KNOWN_TRACK_SECTION_CODE_MAP[sec["id"].lower()] = sec["id"]
    KNOWN_TRACK_SECTION_CODE_MAP[sec["code"].lower()] = sec["id"]

DIRECTION_MAP = {
    "UP": "UP", "U": "UP", "UP MAIN": "UP", "UP_LINE": "UP",
    "DN": "DN", "DOWN": "DN", "D": "DN", "DOWN MAIN": "DN", "DN_LINE": "DN",
    "BOTH": "BOTH", "BI": "BOTH", "BIDIRECTIONAL": "BOTH",
}

TRAIN_CATEGORY_MAP = {
    "EXPRESS": "Express", "EXP": "Express", "SUPERFAST": "Express",
    "RAJDHANI": "Express", "SHATABDI": "Express", "VANDE BHARAT": "Express",
    "PASSENGER": "Passenger", "PASS": "Passenger", "MEMU": "Passenger",
    "EMU": "Passenger", "LOCAL": "Passenger", "SHUTTLE": "Passenger",
    "FREIGHT": "Freight", "FRT": "Freight", "GOODS": "Freight",
    "COAL": "Freight", "CONTAINER": "Freight", "HEAVY HAUL": "Freight",
    "SPECIAL": "Special", "SPL": "Special", "INSPECTION": "Special", "TOWER": "Special",
}

PRIORITY_MAP = {
    "HIGH": "High", "H": "High", "1": "High", "P1": "High", "URGENT": "High", "CRITICAL": "High",
    "MEDIUM": "Medium", "MED": "Medium", "M": "Medium", "2": "Medium", "P2": "Medium", "NORMAL": "Medium",
    "LOW": "Low", "L": "Low", "3": "Low", "P3": "Low",
}


def build_field_mapping(detected_columns: List[str], dataset_category: str) -> Dict[str, str]:
    """Builds deterministic source_column -> canonical_field mapping for a dataset category."""
    target_fields = CATEGORY_FIELDS.get(dataset_category, CATEGORY_FIELDS["TRAIN_TIMETABLE"])
    normalized_lookup: Dict[str, str] = {}
    for canonical in target_fields:
        for alias in FIELD_ALIASES.get(canonical, [canonical]):
            normalized_lookup[alias.lower()] = canonical

    mapping: Dict[str, str] = {}
    used_targets = set()
    for col in detected_columns:
        clean_col = re.sub(r"[\s\-]+", "_", col.strip().lower())
        canonical = normalized_lookup.get(clean_col) or normalized_lookup.get(col.strip().lower())
        if canonical and canonical not in used_targets:
            mapping[col] = canonical
            used_targets.add(canonical)
    return mapping


def normalize_time_string(raw_val: Any) -> Tuple[Optional[str], bool]:
    """Normalizes common 24-hour time formats ('6:00', '06.00', '0600', '06:00:00') to 'HH:MM'.

    Returns (normalized_str_or_raw, was_valid).
    """
    if raw_val is None:
        return None, False
    s = str(raw_val).strip()
    if not s:
        return None, False

    # HH:MM or H:MM
    m = re.match(r"^([0-1]?[0-9]|2[0-3]):([0-5][0-9])(?::[0-5][0-9])?$", s)
    if m:
        return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}", True

    # HH.MM or H.MM
    m = re.match(r"^([0-1]?[0-9]|2[0-3])\.([0-5][0-9])$", s)
    if m:
        return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}", True

    # HHMM (4 digits)
    m = re.match(r"^([0-1][0-9]|2[0-3])([0-5][0-9])$", s)
    if m:
        return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}", True

    return s, False


def normalize_station_code(raw_val: Any, known_codes: Optional[set] = None) -> Tuple[Optional[str], bool]:
    """Normalizes known station codes/names unambiguously. Never guesses unknown names."""
    if raw_val is None:
        return None, False
    s = str(raw_val).strip()
    if not s:
        return None, False

    key = s.lower()
    if key in KNOWN_STATION_NAME_MAP:
        return KNOWN_STATION_NAME_MAP[key], True

    upper = s.upper()
    if known_codes and upper in known_codes:
        return upper, True

    # Accept short alphanumeric codes (2-8 uppercase letters/digits without spaces) as normalized code
    if re.match(r"^[A-Z0-9]{2,8}$", upper):
        return upper, True

    # Multi-word or unrecognized name cannot be silently guessed
    return s, False


def normalize_track_section(raw_val: Any, known_sections: Optional[set] = None) -> Tuple[Optional[str], bool]:
    """Normalizes unambiguous track section identifiers without guessing ambiguous segments."""
    if raw_val is None:
        return None, False
    s = str(raw_val).strip()
    if not s:
        return None, False

    key = s.lower()
    if key in KNOWN_TRACK_SECTION_CODE_MAP:
        return KNOWN_TRACK_SECTION_CODE_MAP[key], True

    upper = re.sub(r"\s+", "-", s.upper())
    if known_sections and upper in known_sections:
        return upper, True

    return upper, False


def normalize_direction(raw_val: Any) -> Tuple[Optional[str], bool]:
    if raw_val is None:
        return None, False
    s = str(raw_val).strip().upper()
    if not s:
        return None, False
    mapped = DIRECTION_MAP.get(s)
    return (mapped, True) if mapped else (s, False)


def normalize_category(raw_val: Any) -> Tuple[Optional[str], bool]:
    if raw_val is None:
        return None, False
    s = str(raw_val).strip().upper()
    if not s:
        return None, False
    mapped = TRAIN_CATEGORY_MAP.get(s)
    return (mapped, True) if mapped else (str(raw_val).strip(), False)


def normalize_priority(raw_val: Any) -> Tuple[Optional[str], bool]:
    if raw_val is None:
        return None, False
    s = str(raw_val).strip().upper()
    if not s:
        return None, False
    mapped = PRIORITY_MAP.get(s)
    return (mapped, True) if mapped else (str(raw_val).strip(), False)


def normalize_record(
    raw_data: Dict[str, Any],
    field_mapping: Dict[str, str],
    dataset_category: str,
    known_station_codes: Optional[set] = None,
    known_section_codes: Optional[set] = None,
) -> Dict[str, Any]:
    """Transforms a raw record dictionary into a canonical dictionary according to dataset_category."""
    # Map aliased source keys -> canonical keys
    mapped: Dict[str, Any] = {}
    for src_col, val in raw_data.items():
        canonical = field_mapping.get(src_col)
        if canonical:
            mapped[canonical] = val.strip() if isinstance(val, str) else val

    if dataset_category == "TRAIN_TIMETABLE":
        tnum = str(mapped.get("train_number") or "").strip().upper() or None
        tname = str(mapped.get("train_name") or "").strip() or None
        cat, _ = normalize_category(mapped.get("category"))
        orig, _ = normalize_station_code(mapped.get("origin"), known_station_codes)
        dest, _ = normalize_station_code(mapped.get("destination"), known_station_codes)
        prio, _ = normalize_priority(mapped.get("priority"))
        dep, _ = normalize_time_string(mapped.get("departure_time"))
        arr, _ = normalize_time_string(mapped.get("arrival_time"))
        sec, _ = normalize_track_section(mapped.get("track_section"), known_section_codes)
        direction, _ = normalize_direction(mapped.get("direction"))
        status_val = str(mapped.get("status") or "SCHEDULED").strip().upper()

        return {
            "train_number": tnum,
            "train_name": tname,
            "category": cat,
            "origin": orig,
            "destination": dest,
            "priority": prio,
            "departure_time": dep,
            "arrival_time": arr,
            "track_section": sec,
            "direction": direction,
            "status": status_val,
        }

    if dataset_category == "STATIONS":
        code, _ = normalize_station_code(mapped.get("code"), known_station_codes)
        name = str(mapped.get("name") or "").strip() or None
        zone = str(mapped.get("zone") or "NR").strip().upper()
        division = str(mapped.get("division") or "Delhi (DLI)").strip()
        platforms = mapped.get("number_of_platforms")
        try:
            platforms_int = int(platforms) if platforms not in (None, "") else 2
        except (ValueError, TypeError):
            platforms_int = platforms
        lat = mapped.get("latitude")
        lon = mapped.get("longitude")
        try:
            lat_f = float(lat) if lat not in (None, "") else None
        except (ValueError, TypeError):
            lat_f = lat
        try:
            lon_f = float(lon) if lon not in (None, "") else None
        except (ValueError, TypeError):
            lon_f = lon

        return {
            "code": code,
            "name": name,
            "zone": zone,
            "division": division,
            "number_of_platforms": platforms_int,
            "latitude": lat_f,
            "longitude": lon_f,
        }

    if dataset_category == "TRACK_SECTIONS":
        sec_code, _ = normalize_track_section(mapped.get("section_code"), known_section_codes)
        name = str(mapped.get("name") or "").strip() or None
        start_st, _ = normalize_station_code(mapped.get("start_station_code"), known_station_codes)
        end_st, _ = normalize_station_code(mapped.get("end_station_code"), known_station_codes)
        length = mapped.get("length_km")
        try:
            length_f = float(length) if length not in (None, "") else None
        except (ValueError, TypeError):
            length_f = length
        line_type = str(mapped.get("line_type") or "MAIN").strip().upper()
        elec = str(mapped.get("electrification_type") or "25kV AC").strip()
        speed = mapped.get("max_permissible_speed_kmh")
        try:
            speed_int = int(speed) if speed not in (None, "") else 110
        except (ValueError, TypeError):
            speed_int = speed

        return {
            "section_code": sec_code,
            "name": name,
            "start_station_code": start_st,
            "end_station_code": end_st,
            "length_km": length_f,
            "line_type": line_type,
            "electrification_type": elec,
            "max_permissible_speed_kmh": speed_int,
        }

    if dataset_category == "MAINTENANCE_BLOCKS":
        bcode = str(mapped.get("block_code") or "").strip().upper() or None
        title = str(mapped.get("title") or "").strip() or None
        corridor = str(mapped.get("corridor_name") or "Northern Corridor (NDLS - CNB)").strip()
        sec_id, _ = normalize_track_section(mapped.get("track_section_id"), known_section_codes)
        direction, _ = normalize_direction(mapped.get("direction") or "UP")
        mtype = str(mapped.get("maintenance_type") or "Ballast Tamping").strip()
        start_t, _ = normalize_time_string(mapped.get("start_time"))
        end_t, _ = normalize_time_string(mapped.get("end_time"))
        dur = mapped.get("requested_duration_minutes")
        try:
            dur_int = int(dur) if dur not in (None, "") else None
        except (ValueError, TypeError):
            dur_int = dur
        prio, _ = normalize_priority(mapped.get("priority") or "Medium")

        return {
            "block_code": bcode,
            "title": title,
            "corridor_name": corridor,
            "track_section_id": sec_id,
            "direction": direction,
            "maintenance_type": mtype,
            "start_time": start_t,
            "end_time": end_t,
            "requested_duration_minutes": dur_int,
            "priority": prio,
            "preferred_alternative": str(mapped.get("preferred_alternative") or "").strip() or None,
            "description": str(mapped.get("description") or "").strip() or None,
            "notes": str(mapped.get("notes") or "").strip() or None,
        }

    return mapped
