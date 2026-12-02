"""CSV and JSON parsing service for untrusted railway dataset payloads."""

import csv
import io
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

MAX_RECORD_COUNT = 5000
MAX_CELL_LENGTH = 2000


class ParsingError(ValueError):
    """Raised when dataset syntax prevents structured record extraction."""


@dataclass
class ParsedRecord:
    row_number: int
    raw_data: Dict[str, Any]
    structural_errors: List[str] = field(default_factory=list)


@dataclass
class ParsedDatasetResult:
    file_format: str
    detected_columns: List[str]
    records: List[ParsedRecord]
    scenario_metadata: Dict[str, Any] = field(default_factory=dict)
    structural_errors: List[str] = field(default_factory=list)


def _check_record_safety(row_dict: Dict[str, Any], row_num: int) -> List[str]:
    errs: List[str] = []
    for k, v in row_dict.items():
        if v is not None and len(str(v)) > MAX_CELL_LENGTH:
            errs.append(f"Row {row_num} field '{k}' exceeds maximum length ({MAX_CELL_LENGTH} chars).")
    return errs


def parse_csv_dataset(csv_text: str) -> ParsedDatasetResult:
    """Parses CSV text safely into structured ParsedRecords."""
    if not csv_text or not csv_text.strip():
        raise ParsingError("CSV payload is empty.")

    # Guard against excessively huge line counts before full materialization
    stream = io.StringIO(csv_text.strip())
    try:
        reader = csv.reader(stream)
        rows = []
        for idx, row in enumerate(reader):
            if idx > MAX_RECORD_COUNT + 1:
                raise ParsingError(f"CSV exceeds maximum allowed record count of {MAX_RECORD_COUNT}.")
            # Skip completely blank lines
            if not any(cell.strip() for cell in row):
                continue
            rows.append(row)
    except csv.Error as exc:
        raise ParsingError(f"Malformed CSV syntax: {exc}") from exc

    if len(rows) < 2:
        raise ParsingError("CSV must contain a header row and at least one data record.")

    raw_headers = [h.strip() for h in rows[0]]
    if any(not h for h in raw_headers):
        raise ParsingError("CSV header row contains empty column names.")

    if len(set(h.lower() for h in raw_headers)) != len(raw_headers):
        raise ParsingError("CSV header row contains duplicate column names.")

    records: List[ParsedRecord] = []
    global_errors: List[str] = []

    for row_idx, cols in enumerate(rows[1:], start=2):
        row_errors: List[str] = []
        if len(cols) != len(raw_headers):
            row_errors.append(
                f"Malformed CSV row {row_idx}: expected {len(raw_headers)} columns, found {len(cols)}."
            )
            # Pad or slice safely for preview inspection
            padded = (cols + [""] * len(raw_headers))[: len(raw_headers)]
            row_dict = {raw_headers[i]: padded[i].strip() for i in range(len(raw_headers))}
        else:
            row_dict = {raw_headers[i]: cols[i].strip() for i in range(len(raw_headers))}

        row_errors.extend(_check_record_safety(row_dict, row_idx))
        records.append(ParsedRecord(row_number=row_idx, raw_data=row_dict, structural_errors=row_errors))

    return ParsedDatasetResult(
        file_format="CSV",
        detected_columns=raw_headers,
        records=records,
        structural_errors=global_errors,
    )


def parse_json_dataset(json_text: str, dataset_category: str = "TRAIN_TIMETABLE") -> ParsedDatasetResult:
    """Parses JSON text (array of records, entity envelope, or scenario bundle) safely."""
    if not json_text or not json_text.strip():
        raise ParsingError("JSON payload is empty.")

    try:
        payload = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise ParsingError(f"Invalid JSON syntax at line {exc.lineno}, col {exc.colno}: {exc.msg}") from exc

    scenario_meta: Dict[str, Any] = {}
    items: Optional[List[Any]] = None

    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        # Support scenario bundle or explicit entity envelopes
        for key in ("trains", "records", "stations", "track_sections", "maintenance_blocks", "data"):
            if key in payload and isinstance(payload[key], list):
                items = payload[key]
                break
        if items is None:
            raise ParsingError(
                "JSON object must contain a record array under 'trains', 'stations', 'track_sections', 'maintenance_blocks', or 'records'."
            )
        for meta_key in ("id", "scenario_id", "name", "description", "corridor", "corridor_name"):
            if meta_key in payload:
                scenario_meta[meta_key] = payload[meta_key]
    else:
        raise ParsingError("JSON root must be an object or an array of objects.")

    if len(items) == 0:
        raise ParsingError("JSON dataset contains zero records.")

    if len(items) > MAX_RECORD_COUNT:
        raise ParsingError(f"JSON dataset exceeds maximum allowed record count of {MAX_RECORD_COUNT}.")

    detected_cols: List[str] = []
    seen_cols = set()
    records: List[ParsedRecord] = []

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            records.append(
                ParsedRecord(
                    row_number=idx,
                    raw_data={"_raw_item": str(item)[:200]},
                    structural_errors=[f"Record #{idx} must be a JSON object, got {type(item).__name__}."],
                )
            )
            continue

        row_errors = _check_record_safety(item, idx)
        for k in item.keys():
            if k not in seen_cols:
                seen_cols.add(k)
                detected_cols.append(str(k))

        records.append(ParsedRecord(row_number=idx, raw_data=item, structural_errors=row_errors))

    return ParsedDatasetResult(
        file_format="JSON",
        detected_columns=detected_cols,
        records=records,
        scenario_metadata=scenario_meta,
    )


def parse_dataset_text(text: str, file_format: str, dataset_category: str = "TRAIN_TIMETABLE") -> ParsedDatasetResult:
    fmt = file_format.upper()
    if fmt == "CSV":
        return parse_csv_dataset(text)
    if fmt == "JSON":
        return parse_json_dataset(text, dataset_category=dataset_category)
    raise ParsingError(f"Unsupported dataset format '{file_format}'.")
