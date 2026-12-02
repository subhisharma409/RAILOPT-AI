"""Structured Optimization Explanation & Baseline Comparison Service.

Generates deterministic, auditable rationales directly from solver outputs,
hard-constraint evaluations, and objective component breakdowns without hallucination.
"""

from typing import Any, Dict, List, Optional
from backend.app.modules.optimization.impact_evaluator import CandidateEvaluationResult


def build_candidate_rationale(
    cand: CandidateEvaluationResult,
    baseline: Optional[CandidateEvaluationResult],
    is_selected: bool,
) -> Dict[str, Optional[str]]:
    """Builds factual selection or rejection explanation for a candidate window."""
    if not cand.is_feasible:
        rejection = (
            f"Candidate rejected because it violated {len(cand.hard_constraint_violations)} hard constraint(s): "
            + "; ".join(cand.hard_constraint_violations)
        )
        return {"selection_rationale": None, "rejection_reason": rejection}

    reasons: List[str] = []
    if is_selected:
        reasons.append(
            f"Selected as best feasible assignment under active objective weights (score {cand.total_objective_score:.3f}) "
            f"while satisfying all configured hard constraints."
        )
    else:
        reasons.append(
            f"Feasible alternative (score {cand.total_objective_score:.3f}); satisfies all hard constraints."
        )

    if cand.affected_trains_count == 0:
        reasons.append(f"Zero train occupancy overlaps on {cand.slot.track_section_id} during {cand.slot.start_time}-{cand.slot.end_time}.")
    else:
        reasons.append(
            f"Estimated impact: {cand.affected_trains_count} train(s) affected ({cand.affected_high_priority_count} High Priority), "
            f"+{cand.estimated_delay_minutes}m heuristic cumulative delay."
        )

    if baseline and not cand.slot.is_requested_baseline:
        if not baseline.is_feasible:
            reasons.append("Requested baseline window violated hard constraints and is infeasible.")
        else:
            delay_diff = baseline.estimated_delay_minutes - cand.estimated_delay_minutes
            if delay_diff > 0:
                reasons.append(
                    f"Reduces estimated cumulative train delay by {delay_diff}m vs requested baseline "
                    f"with a {cand.slot.deviation_minutes}m schedule shift."
                )
            elif delay_diff == 0:
                reasons.append(
                    f"Matches baseline delay ({cand.estimated_delay_minutes}m) with {cand.slot.deviation_minutes}m shift."
                )
            else:
                reasons.append(
                    f"Incurs +{abs(delay_diff)}m higher delay than baseline due to weighted objective trade-offs."
                )

    return {"selection_rationale": " ".join(reasons), "rejection_reason": None}


def build_baseline_comparison(
    baselines: List[CandidateEvaluationResult],
    selected: List[CandidateEvaluationResult],
    solver_status: str,
) -> Dict[str, Any]:
    """Produces truthful baseline vs optimized comparison across single or multiple tasks."""
    baseline_feasible = all(b.is_feasible for b in baselines) if baselines else False
    baseline_obj = round(sum(b.total_objective_score for b in baselines), 4)
    baseline_delay = sum(b.estimated_delay_minutes for b in baselines)
    baseline_trains = sum(b.affected_trains_count for b in baselines)
    baseline_violations = [v for b in baselines for v in b.hard_constraint_violations]

    if not selected or solver_status in ("INFEASIBLE", "INVALID_INPUT", "SOLVER_ERROR"):
        return {
            "baseline_feasible": baseline_feasible,
            "baseline_objective_score": baseline_obj,
            "baseline_delay_minutes": baseline_delay,
            "baseline_affected_trains": baseline_trains,
            "baseline_violations": baseline_violations,
            "optimized_feasible": False,
            "optimized_objective_score": None,
            "optimized_delay_minutes": None,
            "optimized_affected_trains": None,
            "delay_difference_minutes": None,
            "affected_trains_difference": None,
            "objective_difference": None,
            "schedule_deviation_minutes": None,
            "summary": "No feasible optimized assignment was found under current hard constraints.",
        }

    opt_obj = round(sum(s.total_objective_score for s in selected), 4)
    opt_delay = sum(s.estimated_delay_minutes for s in selected)
    opt_trains = sum(s.affected_trains_count for s in selected)
    total_deviation = sum(s.slot.deviation_minutes for s in selected)

    delay_diff = baseline_delay - opt_delay
    trains_diff = baseline_trains - opt_trains
    obj_diff = round(baseline_obj - opt_obj, 4)

    if not baseline_feasible:
        summary = (
            f"Requested baseline schedule is INFEASIBLE ({len(baseline_violations)} violation(s)). "
            f"Optimized solution finds a feasible schedule with objective {opt_obj:.3f} and +{opt_delay}m estimated delay."
        )
    elif obj_diff > 0:
        summary = (
            f"Optimized schedule improves objective score by {obj_diff:.3f} ({baseline_obj:.3f} -> {opt_obj:.3f}) "
            f"and changes estimated delay by {-delay_diff:+d}m."
        )
    elif obj_diff == 0:
        summary = "Requested baseline window already achieves the best evaluated objective score under current weights."
    else:
        summary = (
            f"Optimized selection has objective {opt_obj:.3f} vs baseline {baseline_obj:.3f}; "
            "review trade-offs before selecting."
        )

    return {
        "baseline_feasible": baseline_feasible,
        "baseline_objective_score": baseline_obj,
        "baseline_delay_minutes": baseline_delay,
        "baseline_affected_trains": baseline_trains,
        "baseline_violations": baseline_violations,
        "optimized_feasible": True,
        "optimized_objective_score": opt_obj,
        "optimized_delay_minutes": opt_delay,
        "optimized_affected_trains": opt_trains,
        "delay_difference_minutes": delay_diff,
        "affected_trains_difference": trains_diff,
        "objective_difference": obj_diff,
        "schedule_deviation_minutes": total_deviation,
        "summary": summary,
    }
