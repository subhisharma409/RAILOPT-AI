"""Railway Domain Data Validation Engine.

Separates rules into:
- STRUCTURAL: Missing required columns/fields, syntax/format violations
- REFERENTIAL: Invalid station or track-section topology references
- DOMAIN_CONSISTENCY: Duplicates, identical origin/destination, invalid duration/intervals
- DATA_QUALITY: Advisory warnings for suspicious or incomplete optional attributes
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from backend.app.services.time_service import time_to_minutes, calculate_duration_minutes

VALID_TRAIN_CATEGORIES = {"Express", "Passenger", "Freight", "Special"}
VALID_PRIORITIES = {"High", "Medium", "Low"}
VALID_TRAIN_DIRECTIONS = {"UP", "DN"}
VALID_BLOCK_DIRECTIONS = {"UP", "DN", "BOTH"}
VALID_MAINTENANCE_TYPES = {
    "Track Renewal",
    "Ballast Tamping",
    "OHE Maintenance",
    "Bridge Inspection",
    "Turnout Replacement",
    "Rail Grinding",
    "Signaling Upgrade",
}


@dataclass
class ValidationFinding:
    rule_id: str
    category: str  # STRUCTURAL, REFERENTIAL, DOMAIN_CONSISTENCY, DATA_QUALITY
    severity: str  # ERROR, WARNING, INFO
    row_number: Optional[int]
    record_identifier: Optional[str]
    field_name: Optional[str]
    raw_value: Optional[str]
    message: str
    suggested_correction: Optional[str] = None


@dataclass
class ValidationExecutionResult:
    findings: List[ValidationFinding] = field(default_factory=list)
    row_statuses: Dict[int, str] = field(default_factory=dict)  # row_number -> VALID | WARNING | ERROR
    duplicate_rows: Set[int] = field(default_factory=set)
    referential_failed_rows: Set[int] = field(default_factory=set)
    consistency_failed_rows: Set[int] = field(default_factory=set)
    structural_failed_rows: Set[int] = field(default_factory=set)


def _add_finding(
    findings: List[ValidationFinding],
    rule_id: str,
    category: str,
    severity: str,
    row_number: Optional[int],
    record_identifier: Optional[str],
    field_name: Optional[str],
    raw_value: Any,
    message: str,
    suggested_correction: Optional[str] = None,
):
    findings.append(
        ValidationFinding(
            rule_id=rule_id,
            category=category,
            severity=severity,
            row_number=row_number,
            record_identifier=record_identifier,
            field_name=field_name,
            raw_value=str(raw_value)[:250] if raw_value is not None else None,
            message=message,
            suggested_correction=suggested_correction,
        )
    )


def validate_normalized_records(
    records: List[Dict[str, Any]],
    row_numbers: List[int],
    raw_records: List[Dict[str, Any]],
    existing_row_errors: List[List[str]],
    dataset_category: str,
    known_station_codes: Set[str],
    known_section_codes: Set[str],
    existing_target_train_numbers: Optional[Set[str]] = None,
    detected_columns: Optional[List[str]] = None,
    field_mappings: Optional[Dict[str, str]] = None,
) -> ValidationExecutionResult:
    """Executes structural, referential, domain consistency, and data quality rules."""
    result = ValidationExecutionResult()
    seen_keys: Set[str] = set()

    # Check unmapped extra columns as INFO advisory
    if detected_columns is not None and field_mappings is not None:
        unmapped = [c for c in detected_columns if c not in field_mappings]
        if unmapped:
            _add_finding(
                result.findings,
                rule_id="QUAL-001",
                category="DATA_QUALITY",
                severity="INFO",
                row_number=None,
                record_identifier=None,
                field_name=", ".join(unmapped[:5]),
                raw_value=None,
                message=f"Unmapped source columns detected and preserved only in raw preview: {', '.join(unmapped)}.",
                suggested_correction="Rename columns to match canonical field aliases if they are required.",
            )

    for idx, norm in enumerate(records):
        row_num = row_numbers[idx]
        raw = raw_records[idx]
        parse_errs = existing_row_errors[idx]
        has_error = False
        has_warning = False

        if parse_errs:
            has_error = True
            result.structural_failed_rows.add(row_num)
            for err_msg in parse_errs:
                _add_finding(
                    result.findings,
                    rule_id="STRUCT-000",
                    category="STRUCTURAL",
                    severity="ERROR",
                    row_number=row_num,
                    record_identifier=None,
                    field_name=None,
                    raw_value=None,
                    message=err_msg,
                    suggested_correction="Ensure row matches CSV/JSON schema and column count.",
                )

        if dataset_category == "TRAIN_TIMETABLE":
            rec_id = str(norm.get("train_number") or f"ROW-{row_num}")
            tnum = norm.get("train_number")
            tname = norm.get("train_name")
            cat = norm.get("category")
            orig = norm.get("origin")
            dest = norm.get("destination")
            prio = norm.get("priority")
            dep = norm.get("departure_time")
            arr = norm.get("arrival_time")
            sec = norm.get("track_section")
            direction = norm.get("direction")

            # STRUCTURAL checks
            if not tnum or not re.match(r"^[A-Z0-9\-]{2,16}$", str(tnum)):
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-01", "STRUCTURAL", "ERROR", row_num, rec_id, "train_number",
                    raw.get("train_number"), "Missing or invalid train_number (expected 2-16 alphanumeric characters).",
                    "Provide a valid train number such as '12001' or 'FR-801'."
                )

            if not tname:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-02", "STRUCTURAL", "ERROR", row_num, rec_id, "train_name",
                    raw.get("train_name"), f"Train '{rec_id}' is missing required train_name.",
                    "Provide descriptive service name."
                )

            if not dep or time_to_minutes(dep) is None:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-03", "STRUCTURAL", "ERROR", row_num, rec_id, "departure_time",
                    raw.get("departure_time") or dep, f"Invalid departure_time '{dep}'. Expected 24-hour HH:MM.",
                    "Format as HH:MM (e.g. 06:00 or 16:45)."
                )

            if not arr or time_to_minutes(arr) is None:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-04", "STRUCTURAL", "ERROR", row_num, rec_id, "arrival_time",
                    raw.get("arrival_time") or arr, f"Invalid arrival_time '{arr}'. Expected 24-hour HH:MM.",
                    "Format as HH:MM (e.g. 10:30 or 21:15)."
                )

            if not cat or cat not in VALID_TRAIN_CATEGORIES:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-05", "STRUCTURAL", "ERROR", row_num, rec_id, "category",
                    cat, f"Invalid train category '{cat}'. Allowed: {', '.join(sorted(VALID_TRAIN_CATEGORIES))}.",
                    "Use Express, Passenger, Freight, or Special."
                )

            if not prio or prio not in VALID_PRIORITIES:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-06", "STRUCTURAL", "ERROR", row_num, rec_id, "priority",
                    prio, f"Invalid priority '{prio}'. Allowed: High, Medium, Low.",
                    "Map priority to High, Medium, or Low."
                )

            if not direction or direction not in VALID_TRAIN_DIRECTIONS:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-TRN-07", "STRUCTURAL", "ERROR", row_num, rec_id, "direction",
                    direction, f"Invalid direction '{direction}'. Allowed: UP or DN.",
                    "Use 'UP' or 'DN'."
                )

            # REFERENTIAL checks
            if not orig:
                has_error = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-01", "REFERENTIAL", "ERROR", row_num, rec_id, "origin",
                    orig, "Missing origin station code.", "Provide valid station code (e.g. NDLS, GZB, CNB)."
                )
            elif orig not in known_station_codes:
                has_warning = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-02", "REFERENTIAL", "WARNING", row_num, rec_id, "origin",
                    orig, f"Origin station '{orig}' is not in registered corridor station catalog ({', '.join(sorted(known_station_codes))}).",
                    "Register station first or verify station code spelling."
                )

            if not dest:
                has_error = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-03", "REFERENTIAL", "ERROR", row_num, rec_id, "destination",
                    dest, "Missing destination station code.", "Provide valid station code (e.g. NDLS, GZB, CNB)."
                )
            elif dest not in known_station_codes:
                has_warning = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-04", "REFERENTIAL", "WARNING", row_num, rec_id, "destination",
                    dest, f"Destination station '{dest}' is not in registered corridor station catalog.",
                    "Register station first or verify station code spelling."
                )

            if not sec:
                has_error = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-05", "REFERENTIAL", "ERROR", row_num, rec_id, "track_section",
                    sec, "Missing track_section reference.", "Assign valid corridor track section (e.g. SEC-NDLS-GZB-UP)."
                )
            elif sec not in known_section_codes:
                has_error = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-TRN-06", "REFERENTIAL", "ERROR", row_num, rec_id, "track_section",
                    sec, f"Track section '{sec}' does not match any registered corridor section ({', '.join(sorted(known_section_codes))}).",
                    "Select a valid track section ID without ambiguous shorthand."
                )

            # DOMAIN CONSISTENCY checks
            if tnum:
                if tnum in seen_keys:
                    has_error = True
                    result.duplicate_rows.add(row_num)
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-TRN-01", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "train_number",
                        tnum, f"Duplicate train_number '{tnum}' detected within uploaded dataset.",
                        "Remove duplicate row or assign a distinct service identifier."
                    )
                seen_keys.add(tnum)

                if existing_target_train_numbers and tnum in existing_target_train_numbers:
                    has_warning = True
                    _add_finding(
                        result.findings, "DOM-TRN-02", "DOMAIN_CONSISTENCY", "WARNING", row_num, rec_id, "train_number",
                        tnum, f"Train '{tnum}' already exists in target baseline scenario.",
                        "Use MERGE_COMPATIBLE or REJECT_CONFLICTS strategy during import."
                    )

            if orig and dest and orig == dest:
                has_error = True
                result.consistency_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "DOM-TRN-03", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "destination",
                    f"{orig} -> {dest}", f"Origin and destination cannot be identical ('{orig}').",
                    "Set distinct origin and destination stations."
                )

            if dep and arr and time_to_minutes(dep) is not None and time_to_minutes(arr) is not None:
                dur = calculate_duration_minutes(dep, arr)
                if dur == 0:
                    has_error = True
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-TRN-04", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "arrival_time",
                        arr, f"Train '{rec_id}' has zero-minute transit duration ({dep} -> {arr}).",
                        "Ensure arrival_time differs from departure_time."
                    )
                elif time_to_minutes(arr) < time_to_minutes(dep):
                    _add_finding(
                        result.findings, "QUAL-TRN-01", "DATA_QUALITY", "INFO", row_num, rec_id, "arrival_time",
                        arr, f"Overnight transit detected ({dep} -> {arr}, duration {dur} mins).",
                        None
                    )

        elif dataset_category == "STATIONS":
            rec_id = str(norm.get("code") or f"ROW-{row_num}")
            code = norm.get("code")
            name = norm.get("name")
            platforms = norm.get("number_of_platforms")

            if not code or not re.match(r"^[A-Z0-9]{2,12}$", str(code)):
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-STN-01", "STRUCTURAL", "ERROR", row_num, rec_id, "code",
                    code, "Missing or invalid station code (2-12 alphanumeric uppercase characters).",
                    "Use standard station code like 'NDLS' or 'CNB'."
                )
            if not name:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-STN-02", "STRUCTURAL", "ERROR", row_num, rec_id, "name",
                    name, f"Station '{rec_id}' is missing station name.",
                    "Provide full station name."
                )
            if isinstance(platforms, int) and platforms <= 0:
                has_error = True
                result.consistency_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "DOM-STN-02", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "number_of_platforms",
                    platforms, "number_of_platforms must be >= 1.", "Provide positive platform count."
                )
            if code:
                if code in seen_keys:
                    has_error = True
                    result.duplicate_rows.add(row_num)
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-STN-01", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "code",
                        code, f"Duplicate station code '{code}' within dataset.", "Deduplicate station rows."
                    )
                seen_keys.add(code)

        elif dataset_category == "TRACK_SECTIONS":
            rec_id = str(norm.get("section_code") or f"ROW-{row_num}")
            sec_code = norm.get("section_code")
            name = norm.get("name")
            st_a = norm.get("start_station_code")
            st_b = norm.get("end_station_code")
            length_km = norm.get("length_km")

            if not sec_code:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-SEC-01", "STRUCTURAL", "ERROR", row_num, rec_id, "section_code",
                    sec_code, "Missing required section_code.", "Provide code such as 'SEC-NDLS-GZB-UP'."
                )
            if not name:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-SEC-02", "STRUCTURAL", "ERROR", row_num, rec_id, "name",
                    name, "Missing track section name.", "Provide descriptive track section name."
                )
            if not isinstance(length_km, (int, float)) or length_km <= 0:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-SEC-03", "STRUCTURAL", "ERROR", row_num, rec_id, "length_km",
                    length_km, "length_km must be a positive number.", "Specify length in kilometers > 0."
                )
            if not st_a or st_a not in known_station_codes:
                has_warning = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-SEC-01", "REFERENTIAL", "WARNING", row_num, rec_id, "start_station_code",
                    st_a, f"Start station '{st_a}' is not yet in registered stations.", "Ensure start station exists before import."
                )
            if not st_b or st_b not in known_station_codes:
                has_warning = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-SEC-02", "REFERENTIAL", "WARNING", row_num, rec_id, "end_station_code",
                    st_b, f"End station '{st_b}' is not yet in registered stations.", "Ensure end station exists before import."
                )
            if sec_code:
                if sec_code in seen_keys:
                    has_error = True
                    result.duplicate_rows.add(row_num)
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-SEC-01", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "section_code",
                        sec_code, f"Duplicate track section '{sec_code}' in dataset.", "Remove duplicate entry."
                    )
                seen_keys.add(sec_code)

        elif dataset_category == "MAINTENANCE_BLOCKS":
            rec_id = str(norm.get("block_code") or f"ROW-{row_num}")
            bcode = norm.get("block_code")
            title = norm.get("title")
            sec_id = norm.get("track_section_id")
            direction = norm.get("direction")
            mtype = norm.get("maintenance_type")
            start_t = norm.get("start_time")
            end_t = norm.get("end_time")

            if not bcode:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-BLK-01", "STRUCTURAL", "ERROR", row_num, rec_id, "block_code",
                    bcode, "Missing required block_code.", "Provide unique code e.g. 'BLK-NDLS-01'."
                )
            if not title:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-BLK-02", "STRUCTURAL", "ERROR", row_num, rec_id, "title",
                    title, "Missing maintenance block title.", "Provide descriptive title."
                )
            if not start_t or time_to_minutes(start_t) is None:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-BLK-03", "STRUCTURAL", "ERROR", row_num, rec_id, "start_time",
                    start_t, f"Invalid start_time '{start_t}'.", "Provide 24h HH:MM format."
                )
            if not end_t or time_to_minutes(end_t) is None:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-BLK-04", "STRUCTURAL", "ERROR", row_num, rec_id, "end_time",
                    end_t, f"Invalid end_time '{end_t}'.", "Provide 24h HH:MM format."
                )
            if not sec_id or sec_id not in known_section_codes:
                has_error = True
                result.referential_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "REF-BLK-01", "REFERENTIAL", "ERROR", row_num, rec_id, "track_section_id",
                    sec_id, f"Track section '{sec_id}' is not registered in corridor topology.",
                    "Select valid corridor track section ID."
                )
            if direction not in VALID_BLOCK_DIRECTIONS:
                has_error = True
                result.structural_failed_rows.add(row_num)
                _add_finding(
                    result.findings, "STRUCT-BLK-05", "STRUCTURAL", "ERROR", row_num, rec_id, "direction",
                    direction, f"Invalid direction '{direction}'. Allowed: UP, DN, BOTH.", "Use UP, DN, or BOTH."
                )
            if mtype not in VALID_MAINTENANCE_TYPES:
                has_warning = True
                _add_finding(
                    result.findings, "QUAL-BLK-01", "DATA_QUALITY", "WARNING", row_num, rec_id, "maintenance_type",
                    mtype, f"Non-standard maintenance category '{mtype}'.",
                    f"Consider using standard type: {', '.join(sorted(VALID_MAINTENANCE_TYPES))}."
                )
            if start_t and end_t and time_to_minutes(start_t) is not None and time_to_minutes(end_t) is not None:
                dur = calculate_duration_minutes(start_t, end_t)
                if dur <= 0:
                    has_error = True
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-BLK-01", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "requested_duration_minutes",
                        dur, "Maintenance block duration must be strictly positive.", "Ensure end_time differs from start_time."
                    )
                elif time_to_minutes(end_t) < time_to_minutes(start_t):
                    _add_finding(
                        result.findings, "QUAL-BLK-02", "DATA_QUALITY", "INFO", row_num, rec_id, "end_time",
                        end_t, f"Overnight maintenance window detected ({start_t} -> {end_t}, {dur} mins).", None
                    )
            if bcode:
                if bcode in seen_keys:
                    has_error = True
                    result.duplicate_rows.add(row_num)
                    result.consistency_failed_rows.add(row_num)
                    _add_finding(
                        result.findings, "DOM-BLK-02", "DOMAIN_CONSISTENCY", "ERROR", row_num, rec_id, "block_code",
                        bcode, f"Duplicate block_code '{bcode}' detected in dataset.", "Use distinct block codes."
                    )
                seen_keys.add(bcode)

        result.row_statuses[row_num] = "ERROR" if has_error else ("WARNING" if has_warning else "VALID")

    return result
