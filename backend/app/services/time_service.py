"""Time manipulation and interval calculation utilities for railway scheduling.
Handles UTC times, 24-hour minute representations, and overnight interval overlaps.
"""

from typing import Optional, List, Tuple
import re


def time_to_minutes(time_str: Optional[str]) -> Optional[int]:
    """Converts 'HH:MM' string to minutes from start of day (0 to 1439)."""
    if not time_str or not isinstance(time_str, str):
        return None
    match = re.match(r"^([0-1]?[0-9]|2[0-3]):([0-5][0-9])$", time_str.strip())
    if not match:
        return None
    hours = int(match.group(1))
    minutes = int(match.group(2))
    return hours * 60 + minutes


def minutes_to_time(total_minutes: Optional[int]) -> str:
    """Converts minutes (0 to 1439 or beyond) to 'HH:MM' 24h format."""
    if total_minutes is None:
        return "00:00"
    normalized = int(total_minutes) % 1440
    if normalized < 0:
        normalized += 1440
    hours = normalized // 60
    minutes = normalized % 60
    return f"{hours:02d}:{minutes:02d}"


def calculate_duration_minutes(start_time_str: str, end_time_str: str) -> int:
    """Calculates duration in minutes between start and end times.
    Correctly accounts for overnight windows (e.g. 22:30 to 02:00 = 210 mins).
    """
    start_min = time_to_minutes(start_time_str)
    end_min = time_to_minutes(end_time_str)
    if start_min is None or end_min is None:
        return 0

    if end_min >= start_min:
        return end_min - start_min
    # Overnight interval crossing midnight: (1440 - start) + end
    return (1440 - start_min) + end_min


def format_duration(duration_minutes: int) -> str:
    """Formats duration in minutes into a human-readable string (e.g. '3h 30m' or '45m')."""
    if duration_minutes <= 0:
        return "0m"
    hours = duration_minutes // 60
    mins = duration_minutes % 60
    if hours > 0 and mins > 0:
        return f"{hours}h {mins}m"
    if hours > 0:
        return f"{hours}h"
    return f"{mins}m"


def get_interval_segments(start_min: int, end_min: int) -> List[Tuple[int, int]]:
    """Decomposes an interval (start, end) into 1 or 2 standard [start, end] segments.
    Handles overnight wrapping.
    """
    if start_min <= end_min:
        return [(start_min, end_min)]
    # Overnight wrapping: wraps from start to midnight (1440), and midnight (0) to end
    return [(start_min, 1440), (0, end_min)]


def is_interval_overlapping(start_a_str: str, end_a_str: str, start_b_str: str, end_b_str: str) -> bool:
    """Checks if two time intervals overlap.
    Correctly supports overnight wrapping intervals.
    Intervals are treated as half-open: [start, end).
    """
    start_a = time_to_minutes(start_a_str)
    end_a = time_to_minutes(end_a_str)
    start_b = time_to_minutes(start_b_str)
    end_b = time_to_minutes(end_b_str)

    if start_a is None or end_a is None or start_b is None or end_b is None:
        return False

    if start_a == end_a or start_b == end_b:
        return False

    segments_a = get_interval_segments(start_a, end_a)
    segments_b = get_interval_segments(start_b, end_b)

    for a1, a2 in segments_a:
        for b1, b2 in segments_b:
            # Overlap condition: a1 < b2 and b1 < a2
            if a1 < b2 and b1 < a2:
                return True

    return False
