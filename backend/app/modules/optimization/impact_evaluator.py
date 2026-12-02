"""Candidate Impact Evaluation & Objective Scoring Service.

Extends Phase 3 SchedulingService overlap and delay estimation rules consistently
across baseline and candidate windows, distinguishing directly calculated metrics
from heuristic delay estimates and incomplete-data warnings.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from backend.app.services.time_service import (
    is_interval_overlapping,
    time_to_minutes,
    calculate_duration_minutes,
)
from backend.app.modules.optimization.candidate_generator import (
    CandidateSlotSpec,
    is_minute_in_horizon,
)
from backend.app.modules.optimization.objective_config import (
    ObjectiveWeightsConfig,
    DELAY_NORM_REF_MINUTES,
    AFFECTED_TRAINS_NORM_REF,
    MAINTENANCE_CONFLICT_NORM_REF,
    DEVIATION_NORM_REF_MINUTES,
    PRIORITY_URGENCY_NORM_REF,
    SCHEDULE_CHANGE_NORM_REF,
    CP_SAT_COST_SCALE,
)


@dataclass
class CandidateEvaluationResult:
    slot: CandidateSlotSpec
    task_title: str
    task_priority: str
    is_feasible: bool
    hard_constraint_violations: List[str] = field(default_factory=list)
    soft_penalties: Dict[str, float] = field(default_factory=dict)
    # Directly calculated metrics
    affected_trains_count: int = 0
    affected_high_priority_count: int = 0
    affected_categories: Dict[str, int] = field(default_factory=dict)
    existing_block_conflicts_count: int = 0
    existing_block_conflict_codes: List[str] = field(default_factory=list)
    # Heuristic delay metrics
    estimated_delay_minutes: int = 0
    max_individual_delay_minutes: int = 0
    impacted_trains: List[Dict[str, Any]] = field(default_factory=list)
    # Objective scoring
    normalized_terms: Dict[str, float] = field(default_factory=dict)
    weighted_components: Dict[str, float] = field(default_factory=dict)
    total_objective_score: float = 0.0
    integer_cp_sat_cost: int = 0
    warnings: List[str] = field(default_factory=list)
    incomplete_trains_count: int = 0


def _priority_delay_minutes(priority: str) -> int:
    """Consistent heuristic delay estimation matching Phase 3 SchedulingService."""
    p = (priority or "Medium").strip()
    if p == "High":
        return 45
    if p == "Medium":
        return 30
    return 15


def _priority_rank(priority: str) -> int:
    p = (priority or "Medium").strip()
    if p == "High":
        return 3
    if p == "Medium":
        return 2
    return 1


def evaluate_candidate_impact(
    slot: CandidateSlotSpec,
    task_title: str,
    task_priority: str,
    trains: List[Dict[str, Any]],
    existing_blocks: List[Dict[str, Any]],
    weights: ObjectiveWeightsConfig,
    horizon_start_time: str = "00:00",
    horizon_end_time: str = "23:59",
    avoid_high_priority_trains: bool = False,
    max_allowed_affected_trains: Optional[int] = None,
    track_section_is_blocked: bool = False,
    known_section_codes: Optional[Set[str]] = None,
    exclude_block_codes: Optional[Set[str]] = None,
) -> CandidateEvaluationResult:
    """Evaluates hard constraints, train & maintenance impacts, and weighted objective terms."""
    violations: List[str] = []
    warnings: List[str] = []

    # HC-DUR: positive duration and horizon boundary
    if slot.duration_minutes <= 0 or slot.duration_minutes > 1440:
        violations.append(
            f"HC-DUR: Maintenance duration ({slot.duration_minutes}m) must be between 1 and 1440 minutes."
        )
    h_start = time_to_minutes(horizon_start_time) or 0
    h_end = time_to_minutes(horizon_end_time)
    if h_end is None:
        h_end = 1439
    if not is_minute_in_horizon(slot.start_minute, slot.duration_minutes, h_start, h_end):
        violations.append(
            f"HC-HORIZON: Window {slot.start_time}-{slot.end_time} falls outside configured horizon {horizon_start_time}-{horizon_end_time}."
        )

    # HC-SEC: valid track section and not physically locked/blocked in catalog
    if known_section_codes is not None and slot.track_section_id not in known_section_codes:
        violations.append(
            f"HC-SEC: Track section '{slot.track_section_id}' does not exist in active corridor topology."
        )
    if track_section_is_blocked:
        violations.append(
            f"HC-SEC-LOCK: Track section '{slot.track_section_id}' is marked physically blocked in network topology."
        )

    # HC-EX-BLK: existing maintenance blocks on same section cannot overlap
    conflict_codes: List[str] = []
    exclude_set = exclude_block_codes or set()
    for blk in existing_blocks:
        bcode = blk.get("block_code") or str(blk.get("id", ""))
        if bcode in exclude_set or bcode == slot.task_code:
            continue
        if blk.get("track_section_id") != slot.track_section_id:
            continue
        b_start = blk.get("start_time")
        b_end = blk.get("end_time")
        if b_start and b_end and is_interval_overlapping(b_start, b_end, slot.start_time, slot.end_time):
            conflict_codes.append(bcode)

    if conflict_codes:
        violations.append(
            f"HC-EX-BLK: Overlaps existing maintenance block(s) {', '.join(conflict_codes)} on section {slot.track_section_id}."
        )

    # Train timetable impact calculation (on same track section)
    impacted_trains: List[Dict[str, Any]] = []
    affected_categories: Dict[str, int] = {}
    total_delay = 0
    max_delay = 0
    high_prio_count = 0
    incomplete_count = 0

    for tr in trains:
        if tr.get("track_section") != slot.track_section_id:
            continue
        dep = tr.get("departure_time")
        arr = tr.get("arrival_time")
        if not dep or not arr or time_to_minutes(dep) is None or time_to_minutes(arr) is None:
            incomplete_count += 1
            continue

        if is_interval_overlapping(dep, arr, slot.start_time, slot.end_time):
            prio = tr.get("priority", "Medium")
            cat = tr.get("category", "Express")
            est_delay = _priority_delay_minutes(prio)
            total_delay += est_delay
            if est_delay > max_delay:
                max_delay = est_delay
            if prio == "High":
                high_prio_count += 1
            affected_categories[cat] = affected_categories.get(cat, 0) + 1

            impacted_trains.append(
                {
                    "train_number": tr.get("train_number", "UNKNOWN"),
                    "train_name": tr.get("train_name", "Unknown Service"),
                    "category": cat,
                    "priority": prio,
                    "departure_time": dep,
                    "arrival_time": arr,
                    "estimated_delay_minutes": est_delay,
                    "regulation_action": "Reroute / Priority Pathing" if prio == "High" else "Loop Siding Regulation",
                }
            )

    if incomplete_count > 0:
        warnings.append(
            f"{incomplete_count} train service(s) on {slot.track_section_id} lacked valid HH:MM timing and could not be impact-evaluated."
        )

    # Configurable hard operational restrictions on trains
    if avoid_high_priority_trains and high_prio_count > 0:
        violations.append(
            f"HC-TRAIN-HARD: Overlaps {high_prio_count} High Priority express train(s) while 'avoid_high_priority_trains' is enabled."
        )
    if max_allowed_affected_trains is not None and len(impacted_trains) > max_allowed_affected_trains:
        violations.append(
            f"HC-TRAIN-CAP: Impacts {len(impacted_trains)} train(s), exceeding configured limit of {max_allowed_affected_trains}."
        )

    # Normalized objective terms
    t_delay = total_delay / DELAY_NORM_REF_MINUTES
    t_affected = len(impacted_trains) / AFFECTED_TRAINS_NORM_REF
    t_maint_conflict = len(conflict_codes) / MAINTENANCE_CONFLICT_NORM_REF
    t_deviation = slot.deviation_minutes / DEVIATION_NORM_REF_MINUTES
    # Higher priority tasks incur slightly lower slot shift penalty relative to delay, or penalize delay proportionally to priority
    t_prio_factor = (high_prio_count * 1.0) / PRIORITY_URGENCY_NORM_REF
    t_sched_change = 0.0 if slot.is_requested_baseline else (1.0 / SCHEDULE_CHANGE_NORM_REF)

    normalized_terms = {
        "train_delay_norm": round(t_delay, 4),
        "affected_trains_norm": round(t_affected, 4),
        "maintenance_conflict_norm": round(t_maint_conflict, 4),
        "requested_time_deviation_norm": round(t_deviation, 4),
        "priority_penalty_norm": round(t_prio_factor, 4),
        "schedule_change_norm": round(t_sched_change, 4),
    }

    weighted_components = {
        "train_delay_cost": round(weights.w1_train_delay * t_delay, 4),
        "affected_trains_cost": round(weights.w2_affected_trains * t_affected, 4),
        "maintenance_conflict_cost": round(weights.w3_maintenance_conflict * t_maint_conflict, 4),
        "requested_time_deviation_cost": round(weights.w4_requested_time_deviation * t_deviation, 4),
        "priority_penalty_cost": round(weights.w5_priority_penalty * t_prio_factor, 4),
        "schedule_change_cost": round(weights.w6_schedule_change * t_sched_change, 4),
    }

    total_objective = round(sum(weighted_components.values()), 4)
    cp_cost = max(0, int(round(total_objective * CP_SAT_COST_SCALE)))

    soft_penalties = {
        "estimated_delay_minutes": float(total_delay),
        "affected_trains_count": float(len(impacted_trains)),
        "high_priority_trains_affected": float(high_prio_count),
        "deviation_minutes": float(slot.deviation_minutes),
    }

    return CandidateEvaluationResult(
        slot=slot,
        task_title=task_title,
        task_priority=task_priority,
        is_feasible=(len(violations) == 0),
        hard_constraint_violations=violations,
        soft_penalties=soft_penalties,
        affected_trains_count=len(impacted_trains),
        affected_high_priority_count=high_prio_count,
        affected_categories=affected_categories,
        existing_block_conflicts_count=len(conflict_codes),
        existing_block_conflict_codes=conflict_codes,
        estimated_delay_minutes=total_delay,
        max_individual_delay_minutes=max_delay,
        impacted_trains=impacted_trains,
        normalized_terms=normalized_terms,
        weighted_components=weighted_components,
        total_objective_score=total_objective,
        integer_cp_sat_cost=cp_cost,
        warnings=warnings,
        incomplete_trains_count=incomplete_count,
    )
