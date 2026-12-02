"""Deterministic Data Quality Evaluation Service for RailOpt AI Phase 4."""

from typing import Any, Dict, List
from backend.app.services.normalization_service import CATEGORY_FIELDS
from backend.app.services.validation_service import ValidationExecutionResult
from backend.app.schemas.ingestion import DataQualityMetricsResponse

QUALITY_FORMULA_DOC = (
    "Overall = 0.25*Completeness + 0.25*Validity + 0.20*Uniqueness + "
    "0.15*ReferentialIntegrity + 0.15*Consistency"
)


def evaluate_dataset_quality(
    normalized_records: List[Dict[str, Any]],
    row_numbers: List[int],
    validation_result: ValidationExecutionResult,
    dataset_category: str,
) -> DataQualityMetricsResponse:
    """Computes deterministic, transparent quality metrics across 5 railway dimensions."""
    total_records = len(normalized_records)
    expected_fields = CATEGORY_FIELDS.get(dataset_category, CATEGORY_FIELDS["TRAIN_TIMETABLE"])

    missing_value_counts: Dict[str, int] = {f: 0 for f in expected_fields}
    total_cells = total_records * max(1, len(expected_fields))
    populated_cells = 0

    for rec in normalized_records:
        for field in expected_fields:
            val = rec.get(field)
            if val is None or (isinstance(val, str) and not val.strip()):
                missing_value_counts[field] += 1
            else:
                populated_cells += 1

    # Remove zero-count entries or keep all expected fields for clarity (keep non-zero + summary)
    missing_summary = {k: v for k, v in missing_value_counts.items() if v > 0}

    if total_records == 0:
        return DataQualityMetricsResponse(
            overall_score=0.0,
            completeness_score=0.0,
            validity_score=0.0,
            uniqueness_score=0.0,
            referential_integrity_score=0.0,
            consistency_score=0.0,
            total_records=0,
            valid_records=0,
            invalid_records=0,
            warning_records=0,
            duplicate_records=0,
            error_count=sum(1 for f in validation_result.findings if f.severity == "ERROR"),
            warning_count=sum(1 for f in validation_result.findings if f.severity == "WARNING"),
            info_count=sum(1 for f in validation_result.findings if f.severity == "INFO"),
            missing_value_counts=missing_summary,
            formula_description=QUALITY_FORMULA_DOC,
        )

    valid_records = sum(1 for rn in row_numbers if validation_result.row_statuses.get(rn) == "VALID")
    warning_records = sum(1 for rn in row_numbers if validation_result.row_statuses.get(rn) == "WARNING")
    invalid_records = sum(1 for rn in row_numbers if validation_result.row_statuses.get(rn) == "ERROR")
    duplicate_records = len(validation_result.duplicate_rows)

    completeness_score = round((populated_cells / total_cells) * 100.0, 2)
    validity_score = round(
        ((total_records - len(validation_result.structural_failed_rows)) / total_records) * 100.0, 2
    )
    uniqueness_score = round(((total_records - duplicate_records) / total_records) * 100.0, 2)
    referential_score = round(
        ((total_records - len(validation_result.referential_failed_rows)) / total_records) * 100.0, 2
    )
    consistency_score = round(
        ((total_records - len(validation_result.consistency_failed_rows)) / total_records) * 100.0, 2
    )

    overall_score = round(
        (0.25 * completeness_score)
        + (0.25 * validity_score)
        + (0.20 * uniqueness_score)
        + (0.15 * referential_score)
        + (0.15 * consistency_score),
        2,
    )

    error_count = sum(1 for f in validation_result.findings if f.severity == "ERROR")
    warning_count = sum(1 for f in validation_result.findings if f.severity == "WARNING")
    info_count = sum(1 for f in validation_result.findings if f.severity == "INFO")

    return DataQualityMetricsResponse(
        overall_score=overall_score,
        completeness_score=completeness_score,
        validity_score=validity_score,
        uniqueness_score=uniqueness_score,
        referential_integrity_score=referential_score,
        consistency_score=consistency_score,
        total_records=total_records,
        valid_records=valid_records,
        invalid_records=invalid_records,
        warning_records=warning_records,
        duplicate_records=duplicate_records,
        error_count=error_count,
        warning_count=warning_count,
        info_count=info_count,
        missing_value_counts=missing_summary,
        formula_description=QUALITY_FORMULA_DOC,
    )
