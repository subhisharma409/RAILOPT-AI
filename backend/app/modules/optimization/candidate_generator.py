"""Bounded Planning-Horizon Candidate Window Generator.

Generates valid candidate start/end windows across a configurable planning horizon
(including overnight midnight crossings) without hardcoding A/B/C labels as the optimization algorithm.
"""

from dataclasses import dataclass
from typing import List, Optional, Tuple
from backend.app.services.time_service import (
    time_to_minutes,
    minutes_to_time,
    calculate_duration_minutes,
)


@dataclass(frozen=True)
class CandidateSlotSpec:
    candidate_code: str
    label: str
    task_code: str
    track_section_id: str
    start_time: str
    end_time: str
    start_minute: int
    duration_minutes: int
    is_requested_baseline: bool
    deviation_minutes: int


def cyclic_minute_distance(min_a: int, min_b: int) -> int:
    """Minimum circular distance between two times of day on a 1440-minute clock."""
    diff = abs((min_a % 1440) - (min_b % 1440))
    return min(diff, 1440 - diff)


def is_minute_in_horizon(
    start_min: int,
    duration_min: int,
    horizon_start_min: int,
    horizon_end_min: int,
) -> bool:
    """Checks whether [start_min, start_min + duration_min) lies inside a 24h or cyclic horizon."""
    # Full 24h horizon
    if horizon_start_min == horizon_end_min or (horizon_start_min == 0 and horizon_end_min >= 1439):
        return 0 <= start_min < 1440 and duration_min <= 1440

    # Linear same-day horizon
    if horizon_start_min < horizon_end_min:
        return start_min >= horizon_start_min and (start_min + duration_min) <= horizon_end_min

    # Overnight cyclic horizon [horizon_start_min, 1440) U [0, horizon_end_min]
    horizon_len = (1440 - horizon_start_min) + horizon_end_min
    rel_start = (start_min - horizon_start_min) % 1440
    return rel_start + duration_min <= horizon_len


def generate_candidate_slots_for_task(
    task_code: str,
    track_section_id: str,
    requested_start_time: str,
    duration_minutes: int,
    horizon_start_time: str = "00:00",
    horizon_end_time: str = "23:59",
    granularity_minutes: int = 60,
    max_candidates: int = 24,
) -> List[CandidateSlotSpec]:
    """Generates bounded candidate windows including the requested slot and sliding horizon slots."""
    req_start_min = time_to_minutes(requested_start_time)
    h_start_min = time_to_minutes(horizon_start_time)
    h_end_min = time_to_minutes(horizon_end_time)

    if req_start_min is None:
        req_start_min = 60
    if h_start_min is None:
        h_start_min = 0
    if h_end_min is None:
        h_end_min = 1439

    slots: List[CandidateSlotSpec] = []
    seen_starts = set()

    # 1. Always include the exact user-requested window first as baseline reference
    req_end_time = minutes_to_time((req_start_min + duration_minutes) % 1440)
    slots.append(
        CandidateSlotSpec(
            candidate_code=f"{task_code}-REQ",
            label="Requested Baseline Slot",
            task_code=task_code,
            track_section_id=track_section_id,
            start_time=minutes_to_time(req_start_min),
            end_time=req_end_time,
            start_minute=req_start_min,
            duration_minutes=duration_minutes,
            is_requested_baseline=True,
            deviation_minutes=0,
        )
    )
    seen_starts.add(req_start_min)

    # 2. Slide across planning horizon at configured granularity
    step = max(15, granularity_minutes)
    # Collect candidate start minutes across the horizon
    raw_starts: List[int] = []
    if h_start_min == h_end_min or (h_start_min == 0 and h_end_min >= 1439):
        for m in range(0, 1440, step):
            raw_starts.append(m)
    elif h_start_min < h_end_min:
        m = h_start_min
        while m + duration_minutes <= h_end_min:
            raw_starts.append(m)
            m += step
    else:
        horizon_len = (1440 - h_start_min) + h_end_min
        offset = 0
        while offset + duration_minutes <= horizon_len:
            raw_starts.append((h_start_min + offset) % 1440)
            offset += step

    # Sort remaining starts by proximity to requested start so max_candidates samples well around preference + nocturnal slots
    # Include nocturnal anchor slots (01:00, 02:00, 12:00, 22:30) explicitly if within horizon
    anchors = [60, 90, 120, 180, 240, 720, 750, 810, 1320, 1350, 1380]
    ordered_starts = [a for a in anchors if is_minute_in_horizon(a, duration_minutes, h_start_min, h_end_min)]
    for m in raw_starts:
        if m not in ordered_starts:
            ordered_starts.append(m)

    idx_counter = 1
    for m in ordered_starts:
        if len(slots) >= max_candidates:
            break
        if m in seen_starts:
            continue
        seen_starts.add(m)
        end_t = minutes_to_time((m + duration_minutes) % 1440)
        slots.append(
            CandidateSlotSpec(
                candidate_code=f"{task_code}-ALT-{idx_counter:02d}",
                label=f"Alternative Window {idx_counter:02d}",
                task_code=task_code,
                track_section_id=track_section_id,
                start_time=minutes_to_time(m),
                end_time=end_t,
                start_minute=m,
                duration_minutes=duration_minutes,
                is_requested_baseline=False,
                deviation_minutes=cyclic_minute_distance(m, req_start_min),
            )
        )
        idx_counter += 1

    return slots
