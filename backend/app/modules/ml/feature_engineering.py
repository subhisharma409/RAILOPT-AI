"""Reusable Feature Engineering, Data Sufficiency Assessment, Chronological Splitting & Leakage Prevention."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.models.train import Train
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.dataset import Dataset
from backend.app.models.scheduling_evaluation import SchedulingEvaluation
from backend.app.services.time_service import time_to_minutes


class DataLeakageError(ValueError):
    """Raised when a training split violates chronological ordering or leaks future/target features."""


@dataclass
class TaskSufficiencyInfo:
    prediction_task: str
    historical_status: str  # SUFFICIENT, INSUFFICIENT_DATA
    historical_records_count: int
    missing_labels_reason: Optional[str]
    synthetic_experiment_supported: bool
    recommended_environment: str  # HISTORICAL or SYNTHETIC_EXPERIMENT
    required_features: List[str]
    target_definition: str


def assess_data_sufficiency(db: Session) -> Dict[str, Any]:
    """Audits actual PostgreSQL tables to report historical data availability vs synthetic experiment readiness."""
    train_count = db.query(func.count(Train.id)).scalar() or 0
    block_count = db.query(func.count(MaintenanceBlock.id)).scalar() or 0
    eval_count = db.query(func.count(SchedulingEvaluation.id)).scalar() or 0
    dataset_count = db.query(func.count(Dataset.id)).scalar() or 0

    tasks = [
        TaskSufficiencyInfo(
            prediction_task="TRAIN_DELAY",
            historical_status="INSUFFICIENT_DATA",
            historical_records_count=0,
            missing_labels_reason=(
                f"Database has {train_count} scheduled Train timetable rows, but zero historical actual_arrival/actual_departure "
                "timestamps or observed delay_minutes labels."
            ),
            synthetic_experiment_supported=True,
            recommended_environment="SYNTHETIC_EXPERIMENT",
            required_features=["category", "priority", "track_section", "hour", "day_of_week", "scheduled_duration_min", "prior_hour_density", "active_maintenance_overlap"],
            target_definition="delay_minutes = ACTUAL_EVENT_TIME - SCHEDULED_EVENT_TIME (minutes)",
        ),
        TaskSufficiencyInfo(
            prediction_task="TRAFFIC_DENSITY",
            historical_status="INSUFFICIENT_DATA",
            historical_records_count=0,
            missing_labels_reason=(
                "No multi-day historical timestamped movement log exists in PostgreSQL; only static daily timetable schedules are stored."
            ),
            synthetic_experiment_supported=True,
            recommended_environment="SYNTHETIC_EXPERIMENT",
            required_features=["track_section", "hour", "day_of_week", "is_weekend", "lag_1", "lag_2", "lag_prev_day", "rolling_mean_4"],
            target_definition="movement_count = scheduled/observed train movements per track_section per time bucket",
        ),
        TaskSufficiencyInfo(
            prediction_task="MAINTENANCE_IMPACT",
            historical_status="INSUFFICIENT_DATA",
            historical_records_count=0,
            missing_labels_reason=(
                f"{eval_count} deterministic simulation evaluations exist, but zero real historical post-possession delay logs exist."
            ),
            synthetic_experiment_supported=True,
            recommended_environment="SYNTHETIC_EXPERIMENT",
            required_features=["track_section_id", "start_hour", "duration_minutes", "scheduled_trains_in_window", "high_priority_trains_in_window", "existing_blocks_overlap", "historical_section_density"],
            target_definition="observed_cumulative_delay_minutes (synthetic knock-on queuing experiment)",
        ),
        TaskSufficiencyInfo(
            prediction_task="DISRUPTION_RISK",
            historical_status="INSUFFICIENT_DATA",
            historical_records_count=0,
            missing_labels_reason="No historical observed delay/disruption incident labels exist in PostgreSQL.",
            synthetic_experiment_supported=True,
            recommended_environment="SYNTHETIC_EXPERIMENT",
            required_features=["category", "priority", "track_section", "hour", "prior_hour_density", "active_maintenance_overlap"],
            target_definition="disruption_risk in {LOW (<15m), MEDIUM (15-39m), HIGH (>=40m)}",
        ),
        TaskSufficiencyInfo(
            prediction_task="ANOMALY_DETECTION",
            historical_status="INSUFFICIENT_DATA",
            historical_records_count=0,
            missing_labels_reason="Insufficient real multi-day telemetry; unsupervised anomaly scoring verified on synthetic operational stream + live schedule outlier checks.",
            synthetic_experiment_supported=True,
            recommended_environment="SYNTHETIC_EXPERIMENT",
            required_features=["delay_minutes", "prior_hour_density", "scheduled_duration_min", "active_maintenance_overlap"],
            target_definition="Unsupervised anomaly score (-1 outlier / +1 normal via IsolationForest & Z-score baseline)",
        ),
        TaskSufficiencyInfo(
            prediction_task="PREDICTIVE_MAINTENANCE",
            historical_status="PARTIAL_DESCRIPTIVE_ONLY",
            historical_records_count=block_count,
            missing_labels_reason=(
                f"{block_count} maintenance block drafts exist, but zero equipment failure records, ultrasonic defects, or sensor telemetry exist. "
                "Failure prediction is NOT supported; descriptive heuristic indicators only."
            ),
            synthetic_experiment_supported=False,
            recommended_environment="HEURISTIC_INDICATOR",
            required_features=["track_section_id", "maintenance_type", "requested_duration_minutes", "priority"],
            target_definition="Heuristic maintenance intensity indicator (NOT a failure probability)",
        ),
    ]

    return {
        "database_counts": {
            "trains": train_count,
            "maintenance_blocks": block_count,
            "scheduling_evaluations": eval_count,
            "ingested_datasets": dataset_count,
        },
        "historical_vs_synthetic_policy": (
            "Historical real railway observations and synthetic experiment data are strictly separated. "
            "Because PostgreSQL currently contains synthetic timetables without historical actual timestamps or failure labels, "
            "supervised ML models run strictly as labeled SYNTHETIC-DATA-BASED EXPERIMENTS."
        ),
        "tasks": [
            {
                "prediction_task": t.prediction_task,
                "historical_status": t.historical_status,
                "historical_records_count": t.historical_records_count,
                "missing_labels_reason": t.missing_labels_reason,
                "synthetic_experiment_supported": t.synthetic_experiment_supported,
                "recommended_environment": t.recommended_environment,
                "required_features": t.required_features,
                "target_definition": t.target_definition,
            }
            for t in tasks
        ],
    }


def chronological_train_val_test_split(
    df: pd.DataFrame,
    time_col: str,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Splits a DataFrame strictly in chronological order without shuffling."""
    if time_col not in df.columns:
        raise DataLeakageError(f"Timestamp column '{time_col}' missing for temporal split.")
    if len(df) < 15:
        raise DataLeakageError(f"Insufficient records ({len(df)}) for chronological train/val/test split (min 15).")

    ordered = df.sort_values(time_col).reset_index(drop=True)
    n = len(ordered)
    i_train = int(n * train_frac)
    i_val = int(n * (train_frac + val_frac))

    train_df = ordered.iloc[:i_train].copy()
    val_df = ordered.iloc[i_train:i_val].copy()
    test_df = ordered.iloc[i_val:].copy()

    # Enforce strict boundary separation so simultaneous boundary rows don't straddle train & test
    max_train_ts = train_df[time_col].max()
    val_df = val_df[val_df[time_col] > max_train_ts].copy()
    if len(val_df) == 0:
        raise DataLeakageError("Validation split empty after strict temporal boundary enforcement.")
    max_val_ts = val_df[time_col].max()
    test_df = test_df[test_df[time_col] > max_val_ts].copy()
    if len(test_df) == 0:
        raise DataLeakageError("Test split empty after strict temporal boundary enforcement.")

    return train_df, val_df, test_df


def verify_no_temporal_leakage(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
    time_col: str,
    target_col: str,
    feature_cols: List[str],
    entity_key_cols: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Explicitly asserts zero temporal leakage, target leakage, or cross-split duplication."""
    if target_col in feature_cols:
        raise DataLeakageError(f"Target column '{target_col}' leaked inside feature_cols!")

    max_train = train_df[time_col].max()
    min_val = val_df[time_col].min()
    max_val = val_df[time_col].max()
    min_test = test_df[time_col].min()

    if not (max_train < min_val and max_val < min_test):
        raise DataLeakageError(
            f"Temporal ordering violated: train_max={max_train}, val_min={min_val}, val_max={max_val}, test_min={min_test}"
        )

    if entity_key_cols:
        cols = [time_col] + entity_key_cols
        train_keys = set(train_df[cols].itertuples(index=False, name=None))
        test_keys = set(test_df[cols].itertuples(index=False, name=None))
        overlap = train_keys & test_keys
        if overlap:
            raise DataLeakageError(f"Found {len(overlap)} duplicate (time, entity) rows across train and test splits.")

    return {
        "leakage_checks_passed": True,
        "train_rows": len(train_df),
        "val_rows": len(val_df),
        "test_rows": len(test_df),
        "train_range": [str(train_df[time_col].min()), str(max_train)],
        "val_range": [str(min_val), str(max_val)],
        "test_range": [str(min_test), str(test_df[time_col].max())],
    }


def add_cyclical_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Adds non-leaky hour sin/cos embeddings cleanly."""
    out = df.copy()
    if "hour" in out.columns:
        rad = 2.0 * np.pi * (out["hour"].astype(float) / 24.0)
        out["sin_hour"] = np.round(np.sin(rad), 6)
        out["cos_hour"] = np.round(np.cos(rad), 6)
    return out


def compute_train_single_feature_row(
    category: str,
    priority: str,
    track_section: str,
    departure_time: str,
    arrival_time: str,
    day_of_week: int,
    prior_hour_density: int,
    active_maintenance_overlap: int,
) -> Tuple[pd.DataFrame, List[str]]:
    """Builds a single inference feature row and returns any data-quality warnings."""
    warnings: List[str] = []
    dep_min = time_to_minutes(departure_time)
    arr_min = time_to_minutes(arrival_time)

    if dep_min is None:
        dep_min = 480
        warnings.append("Missing or invalid departure_time; defaulted to 08:00 for estimation.")
    if arr_min is None:
        sched_dur = 180
        warnings.append("Missing or invalid arrival_time; defaulted scheduled_duration_min to 180m.")
    else:
        sched_dur = arr_min - dep_min if arr_min >= dep_min else (1440 - dep_min) + arr_min

    hour = dep_min // 60
    is_weekend = 1 if day_of_week >= 5 else 0
    is_peak = 1 if (6 <= hour <= 10 or 16 <= hour <= 21) else 0
    is_nocturnal = 1 if (0 <= hour <= 4 or hour >= 22) else 0

    df = pd.DataFrame(
        [
            {
                "category": category or "Express",
                "priority": priority or "Medium",
                "track_section": track_section or "SEC-NDLS-GZB-UP",
                "hour": hour,
                "day_of_week": int(day_of_week) % 7,
                "is_weekend": is_weekend,
                "is_peak_hour": is_peak,
                "is_nocturnal": is_nocturnal,
                "scheduled_dep_min": dep_min,
                "scheduled_duration_min": sched_dur,
                "prior_hour_density": int(prior_hour_density),
                "active_maintenance_overlap": int(active_maintenance_overlap),
            }
        ]
    )
    return add_cyclical_time_features(df), warnings
