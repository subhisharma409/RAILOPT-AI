"""Deterministic, Reproducible Synthetic Railway Operational Data Generator.

Explicitly separated from real/historical Indian Railways data.
Used solely for controlled ML experiments when genuine historical actual-event timestamps
or equipment failure labels are absent from the database.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Tuple
import numpy as np
import pandas as pd

SYNTHETIC_DATA_PROVENANCE = "RailOpt Synthetic ML Experiment Generator v1.0 (seed-controlled, non-operational)"
CORRIDOR_SECTIONS = [
    "SEC-NDLS-GZB-UP",
    "SEC-NDLS-GZB-DN",
    "SEC-GZB-CNB-UP",
    "SEC-GZB-CNB-DN",
    "SEC-GZB-YARD-LOOP",
]

BASE_TRAINS_CATALOG = [
    ("12001", "Express", "High", "NDLS", "CNB", 360, 270, "SEC-NDLS-GZB-UP"),
    ("12002", "Express", "High", "CNB", "NDLS", 880, 275, "SEC-GZB-CNB-DN"),
    ("12423", "Express", "High", "NDLS", "CNB", 1015, 230, "SEC-NDLS-GZB-UP"),
    ("12424", "Express", "High", "CNB", "NDLS", 510, 230, "SEC-GZB-CNB-DN"),
    ("22436", "Express", "High", "NDLS", "CNB", 365, 480, "SEC-NDLS-GZB-UP"),
    ("14217", "Passenger", "Medium", "CNB", "NDLS", 330, 525, "SEC-GZB-CNB-DN"),
    ("64581", "Passenger", "Low", "NDLS", "GZB", 495, 65, "SEC-NDLS-GZB-UP"),
    ("64582", "Passenger", "Low", "GZB", "NDLS", 580, 65, "SEC-NDLS-GZB-DN"),
    ("64583", "Passenger", "Medium", "NDLS", "GZB", 720, 70, "SEC-NDLS-GZB-UP"),
    ("64585", "Passenger", "Low", "NDLS", "GZB", 1080, 70, "SEC-NDLS-GZB-UP"),
    ("FR-801", "Freight", "Low", "GZB", "CNB", 90, 240, "SEC-GZB-CNB-UP"),
    ("FR-802", "Freight", "Low", "CNB", "GZB", 135, 270, "SEC-GZB-CNB-DN"),
    ("FR-803", "Freight", "Medium", "NDLS", "CNB", 1395, 315, "SEC-NDLS-GZB-UP"),
    ("FR-804", "Freight", "Low", "CNB", "NDLS", 600, 320, "SEC-GZB-CNB-DN"),
    ("FR-805", "Freight", "Medium", "GZB", "CNB", 1320, 310, "SEC-GZB-CNB-UP"),
    ("SP-901", "Special", "High", "NDLS", "GZB", 675, 75, "SEC-NDLS-GZB-UP"),
    ("SP-902", "Special", "Medium", "GZB", "CNB", 825, 135, "SEC-GZB-CNB-DN"),
    ("FR-YARD-1", "Freight", "Low", "GZB", "GZB", 180, 90, "SEC-GZB-YARD-LOOP"),
]


def generate_train_movement_dataset(days: int = 60, seed: int = 42) -> pd.DataFrame:
    """Generates chronological multi-day synthetic train movements with delay & risk labels.

    Target definition:
      delay_minutes = ACTUAL_EVENT_TIME - SCHEDULED_EVENT_TIME (positive = late, negative = early)
      disruption_risk = LOW (<15m), MEDIUM (15..39.9m), HIGH (>=40m)
    """
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 9, 1, 0, 0, tzinfo=timezone.utc)
    records: List[Dict[str, Any]] = []

    # Track past hourly counts per section to build strictly causal prior_hour_density
    section_recent_events: Dict[str, List[datetime]] = {s: [] for s in CORRIDOR_SECTIONS}

    for day_idx in range(days):
        day_dt = start_date + timedelta(days=day_idx)
        dow = day_dt.weekday()
        is_weekend = 1 if dow >= 5 else 0

        # Sort daily trains chronologically by departure minute
        daily_catalog = sorted(BASE_TRAINS_CATALOG, key=lambda x: x[5])
        for tnum, cat, prio, orig, dest, dep_min, sched_dur, sec in daily_catalog:
            # Weekends run fewer commuter specials, occasional extra freight
            if is_weekend and cat == "Passenger" and rng.random() < 0.25:
                continue

            # Small realistic jitter on scheduled dispatch (-5..+5m)
            sched_dt = day_dt + timedelta(minutes=dep_min)
            hour = sched_dt.hour
            is_peak = 1 if (6 <= hour <= 10 or 16 <= hour <= 21) else 0
            is_nocturnal = 1 if (0 <= hour <= 4 or hour >= 22) else 0

            # Strictly causal lookback: count movements on same section in [sched_dt - 120m, sched_dt)
            cutoff = sched_dt - timedelta(minutes=120)
            recent = [ts for ts in section_recent_events[sec] if cutoff <= ts < sched_dt]
            section_recent_events[sec] = recent
            prior_density = len(recent)

            # Simulated active maintenance block window (higher probability overnight)
            maint_prob = 0.35 if is_nocturnal else (0.12 if not is_peak else 0.04)
            active_maint = 1 if rng.random() < maint_prob else 0

            # Delay generation process with non-linear congestion + priority effects + irreducible noise
            base_delay = 2.0
            if cat == "Freight":
                base_delay += 12.0 + 4.5 * is_peak
            elif cat == "Passenger":
                base_delay += 5.0 + 5.5 * is_peak
            elif cat == "Express":
                base_delay += 1.5 + 3.0 * is_peak

            congestion_effect = 3.8 * (prior_density ** 1.2)
            maint_effect = (18.0 if cat == "Freight" else 11.0) * active_maint
            section_factor = 4.0 if "CNB" in sec else (1.5 if "NDLS" in sec else 6.0)
            noise = rng.normal(0.0, 5.5)

            # Inject rare operational disruption anomalies (~3%)
            is_anomaly_injected = False
            if rng.random() < 0.03:
                noise += rng.uniform(35.0, 65.0)
                is_anomaly_injected = True

            delay_minutes = round(float(max(-4.0, base_delay + congestion_effect + maint_effect + section_factor + noise)), 2)

            if delay_minutes >= 40.0:
                risk = "HIGH"
            elif delay_minutes >= 15.0:
                risk = "MEDIUM"
            else:
                risk = "LOW"

            records.append(
                {
                    "event_timestamp": sched_dt,
                    "train_number": tnum,
                    "category": cat,
                    "priority": prio,
                    "origin": orig,
                    "destination": dest,
                    "track_section": sec,
                    "hour": hour,
                    "day_of_week": dow,
                    "is_weekend": is_weekend,
                    "is_peak_hour": is_peak,
                    "is_nocturnal": is_nocturnal,
                    "scheduled_dep_min": dep_min,
                    "scheduled_duration_min": sched_dur,
                    "prior_hour_density": prior_density,
                    "active_maintenance_overlap": active_maint,
                    "delay_minutes": delay_minutes,
                    "disruption_risk": risk,
                    "is_injected_anomaly": is_anomaly_injected,
                    "data_source_type": "SYNTHETIC_EXPERIMENT",
                }
            )
            section_recent_events[sec].append(sched_dt)

    df = pd.DataFrame(records).sort_values("event_timestamp").reset_index(drop=True)
    return df


def generate_traffic_density_series(
    days: int = 60,
    bucket_minutes: int = 60,
    seed: int = 42,
) -> pd.DataFrame:
    """Builds chronological hourly/sub-hourly movement density series with strictly causal lags."""
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 9, 1, 0, 0, tzinfo=timezone.utc)
    buckets_per_day = (24 * 60) // bucket_minutes

    rows: List[Dict[str, Any]] = []
    for sec in CORRIDOR_SECTIONS:
        sec_base = 2.2 if "NDLS" in sec else (1.8 if "CNB" in sec else 0.9)
        counts_history: List[float] = []

        for d in range(days):
            day_dt = start_date + timedelta(days=d)
            dow = day_dt.weekday()
            is_weekend = 1 if dow >= 5 else 0

            for b in range(buckets_per_day):
                bucket_ts = day_dt + timedelta(minutes=b * bucket_minutes)
                hour = bucket_ts.hour
                # Morning & evening commuter waves
                diurnal = (
                    2.6 * np.exp(-((hour - 8) ** 2) / 6.0)
                    + 2.4 * np.exp(-((hour - 18) ** 2) / 6.0)
                    + 0.7 * np.exp(-((hour - 2) ** 2) / 4.0)
                )
                weekend_adj = 0.85 if is_weekend else 1.0
                expected = sec_base + diurnal * weekend_adj
                # Poisson movement count + occasional spike
                spike = 3 if rng.random() < 0.02 else 0
                movement_count = int(rng.poisson(max(0.2, expected)) + spike)

                # Strictly causal lags from prior buckets ONLY
                lag_1 = counts_history[-1] if len(counts_history) >= 1 else movement_count
                lag_2 = counts_history[-2] if len(counts_history) >= 2 else lag_1
                lag_24 = counts_history[-buckets_per_day] if len(counts_history) >= buckets_per_day else expected
                rolling_4 = float(np.mean(counts_history[-4:])) if len(counts_history) >= 1 else expected

                rows.append(
                    {
                        "bucket_timestamp": bucket_ts,
                        "track_section": sec,
                        "hour": hour,
                        "day_of_week": dow,
                        "is_weekend": is_weekend,
                        "bucket_minutes": bucket_minutes,
                        "lag_1": float(lag_1),
                        "lag_2": float(lag_2),
                        "lag_prev_day": float(lag_24),
                        "rolling_mean_4": round(rolling_4, 3),
                        "movement_count": movement_count,
                        "data_source_type": "SYNTHETIC_EXPERIMENT",
                    }
                )
                counts_history.append(float(movement_count))

    df = pd.DataFrame(rows).sort_values(["bucket_timestamp", "track_section"]).reset_index(drop=True)
    return df


def generate_maintenance_impact_dataset(n_events: int = 360, seed: int = 42) -> pd.DataFrame:
    """Generates controlled synthetic maintenance impact experiment records.

    Explicitly incorporates stochastic variation so ML models learn probabilistic
    patterns beyond deterministic Phase 3 overlap lookup.
    """
    rng = np.random.default_rng(seed)
    start_date = datetime(2026, 9, 1, 0, 0, tzinfo=timezone.utc)
    rows: List[Dict[str, Any]] = []

    for idx in range(n_events):
        ev_ts = start_date + timedelta(hours=idx * 4)
        sec = CORRIDOR_SECTIONS[idx % len(CORRIDOR_SECTIONS)]
        start_hour = int(rng.integers(0, 24))
        dur_min = int(rng.choice([90, 120, 150, 180, 210, 240, 300]))
        is_peak = 1 if (6 <= start_hour <= 10 or 16 <= start_hour <= 21) else 0
        scheduled_trains = int(rng.poisson(4.5 if is_peak else (1.1 if start_hour <= 4 else 2.5)))
        high_prio_trains = int(min(scheduled_trains, rng.binomial(scheduled_trains, 0.55 if is_peak else 0.15)))
        existing_block_cnt = int(1 if rng.random() < 0.12 else 0)
        hist_density = round(float(max(0.5, scheduled_trains * 1.15 + rng.normal(0.0, 0.6))), 2)

        # Simulated ground-truth cumulative delay with secondary knock-on queuing effect + noise
        primary_delay = high_prio_trains * 42.0 + (scheduled_trains - high_prio_trains) * 20.0
        knock_on = 0.08 * dur_min * (scheduled_trains ** 1.15) + 35.0 * existing_block_cnt
        noise = rng.normal(0.0, 12.0)
        observed_cum_delay = round(float(max(0.0, primary_delay + knock_on + noise)), 1)
        observed_affected = int(max(0, scheduled_trains + (1 if knock_on > 40 and rng.random() < 0.4 else 0)))

        rows.append(
            {
                "event_timestamp": ev_ts,
                "track_section_id": sec,
                "start_hour": start_hour,
                "duration_minutes": dur_min,
                "is_peak_hour": is_peak,
                "scheduled_trains_in_window": scheduled_trains,
                "high_priority_trains_in_window": high_prio_trains,
                "existing_blocks_overlap": existing_block_cnt,
                "historical_section_density": hist_density,
                "observed_cumulative_delay_minutes": observed_cum_delay,
                "observed_affected_trains": observed_affected,
                "data_source_type": "SYNTHETIC_EXPERIMENT",
            }
        )

    return pd.DataFrame(rows).sort_values("event_timestamp").reset_index(drop=True)
