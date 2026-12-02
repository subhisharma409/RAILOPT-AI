"""Authoritative backend scheduling evaluation service."""

from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models.scenario import Scenario
from backend.app.models.train import Train
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.models.scheduling_evaluation import SchedulingEvaluation
from backend.app.models.candidate_window import CandidateWindow
from backend.app.schemas.maintenance import MaintenanceBlockCreate
from backend.app.schemas.scheduling import (
    EvaluationRequest,
    EvaluationResponse,
    ImpactedTrainDetail,
    DraftCollisionDetail,
    CandidateWindowSchema,
    CandidateWindowsResponse,
)
from backend.app.services.time_service import (
    is_interval_overlapping,
    calculate_duration_minutes,
    minutes_to_time,
    format_duration,
)
from backend.app.services.scenario_service import scenario_service

SAFETY_DISCLAIMER = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class SchedulingService:
    @staticmethod
    def evaluate_draft(
        draft: MaintenanceBlockCreate,
        db: Session,
        scenario_id_str: Optional[str] = None,
        block_id_to_exclude: Optional[int] = None,
    ) -> EvaluationResponse:
        """Evaluates a maintenance block draft against scheduled train services and existing blocks."""
        # Find target scenario
        scenario = None
        if scenario_id_str:
            scenario = scenario_service.get_scenario_by_id_or_code(scenario_id_str, db)
        if not scenario:
            scenarios = scenario_service.list_scenarios(db)
            if scenarios:
                scenario = scenario_service.get_scenario_by_id_or_code(scenarios[0].scenario_id, db)

        trains = []
        if scenario:
            trains = db.query(Train).filter(
                Train.scenario_id == scenario.id,
                Train.track_section == draft.track_section_id
            ).all()

        impacted_trains: List[ImpactedTrainDetail] = []
        total_delay_minutes = 0

        for train in trains:
            overlaps = is_interval_overlapping(
                train.departure_time,
                train.arrival_time,
                draft.start_time,
                draft.end_time
            )
            if overlaps:
                delay = 45 if train.priority == "High" else (30 if train.priority == "Medium" else 15)
                total_delay_minutes += delay
                action = "Reroute / Priority Pathing" if train.priority == "High" else "Loop Siding Regulation"
                severity = "HIGH" if train.priority == "High" else ("MEDIUM" if train.priority == "Medium" else "LOW")
                impacted_trains.append(
                    ImpactedTrainDetail(
                        train_number=train.train_number,
                        train_name=train.train_name,
                        category=train.category,
                        priority=train.priority,
                        departure_time=train.departure_time,
                        arrival_time=train.arrival_time,
                        estimated_delay_minutes=delay,
                        regulation_action=action,
                        conflict_severity=severity,
                    )
                )

        # Check existing blocks on the same section
        draft_collisions: List[DraftCollisionDetail] = []
        other_blocks_query = db.query(MaintenanceBlock).filter(
            MaintenanceBlock.track_section_id == draft.track_section_id
        )
        if block_id_to_exclude:
            other_blocks_query = other_blocks_query.filter(MaintenanceBlock.id != block_id_to_exclude)

        other_blocks = other_blocks_query.all()
        for ob in other_blocks:
            if is_interval_overlapping(ob.start_time, ob.end_time, draft.start_time, draft.end_time):
                draft_collisions.append(
                    DraftCollisionDetail(
                        block_code=ob.block_code,
                        title=ob.title,
                        start_time=ob.start_time,
                        end_time=ob.end_time,
                    )
                )

        # Determine status and score
        status = "FEASIBLE_CANDIDATE"
        feasibility_score = 100

        if draft_collisions:
            status = "CONFLICT_DETECTED"
            feasibility_score -= 50

        high_priority_conflicts = sum(1 for t in impacted_trains if t.priority == "High")
        if high_priority_conflicts > 0:
            status = "CONFLICT_DETECTED"
            feasibility_score -= high_priority_conflicts * 25
        elif impacted_trains:
            status = "REQUIRES_REVIEW"
            feasibility_score -= len(impacted_trains) * 10

        feasibility_score = max(0, min(100, feasibility_score))

        if draft_collisions:
            summary = f"Direct collision with {len(draft_collisions)} active maintenance block(s) on same section."
        elif high_priority_conflicts > 0:
            summary = f"Severe conflict: Intersects {high_priority_conflicts} High Priority express train(s). Delay penalty: +{total_delay_minutes}m."
        elif impacted_trains:
            summary = f"Requires review: Overlaps {len(impacted_trains)} service(s) manageable via loop-line regulation."
        else:
            summary = "Feasible window: Zero train conflicts detected on selected section."

        return EvaluationResponse(
            status=status,
            feasibility_score=feasibility_score,
            total_delay_minutes=total_delay_minutes,
            impacted_trains=impacted_trains,
            draft_collisions=draft_collisions,
            summary=summary,
            disclaimer=SAFETY_DISCLAIMER,
        )

    @staticmethod
    def generate_candidate_windows(
        draft: MaintenanceBlockCreate,
        db: Session,
        scenario_id_str: Optional[str] = None
    ) -> CandidateWindowsResponse:
        duration = calculate_duration_minutes(draft.start_time, draft.end_time) or 180

        # Candidate A: Requested
        eval_a = SchedulingService.evaluate_draft(draft, db, scenario_id_str)
        cand_a = CandidateWindowSchema(
            id="CANDIDATE-A",
            name="Candidate A (Requested Slot)",
            startTime=draft.start_time,
            endTime=draft.end_time,
            durationMinutes=duration,
            feasibilityScore=eval_a.feasibility_score,
            totalDelayMinutes=eval_a.total_delay_minutes,
            badge="RECOMMENDED" if eval_a.feasibility_score >= 80 else ("HIGH CONFLICT" if eval_a.feasibility_score < 50 else "FEASIBLE WITH REGULATION"),
            rationale="Proposed draft window evaluated against active corridor services.",
            isBestChoice=False,
        )

        # Candidate B: Optimal Night Window (01:15 to 01:15 + duration)
        b_start_min = 75  # 01:15
        b_end_min = (b_start_min + duration) % 1440
        b_start = minutes_to_time(b_start_min)
        b_end = minutes_to_time(b_end_min)
        draft_b = draft.model_copy(update={"start_time": b_start, "end_time": b_end})
        eval_b = SchedulingService.evaluate_draft(draft_b, db, scenario_id_str)
        cand_b = CandidateWindowSchema(
            id="CANDIDATE-B",
            name="Candidate B (Optimal Night Window)",
            startTime=b_start,
            endTime=b_end,
            durationMinutes=duration,
            feasibilityScore=eval_b.feasibility_score,
            totalDelayMinutes=eval_b.total_delay_minutes,
            badge="RECOMMENDED" if eval_b.feasibility_score >= 80 else ("HIGH CONFLICT" if eval_b.feasibility_score < 50 else "FEASIBLE WITH REGULATION"),
            rationale="Nocturnal possession minimizing passenger express impact.",
            isBestChoice=False,
        )

        # Candidate C: Midday Post-Peak (12:30 to 12:30 + duration)
        c_start_min = 750  # 12:30
        c_end_min = (c_start_min + duration) % 1440
        c_start = minutes_to_time(c_start_min)
        c_end = minutes_to_time(c_end_min)
        draft_c = draft.model_copy(update={"start_time": c_start, "end_time": c_end})
        eval_c = SchedulingService.evaluate_draft(draft_c, db, scenario_id_str)
        cand_c = CandidateWindowSchema(
            id="CANDIDATE-C",
            name="Candidate C (Midday Post-Peak)",
            startTime=c_start,
            endTime=c_end,
            durationMinutes=duration,
            feasibilityScore=eval_c.feasibility_score,
            totalDelayMinutes=eval_c.total_delay_minutes,
            badge="RECOMMENDED" if eval_c.feasibility_score >= 80 else ("HIGH CONFLICT" if eval_c.feasibility_score < 50 else "FEASIBLE WITH REGULATION"),
            rationale="Afternoon slot between morning and evening commuter waves.",
            isBestChoice=False,
        )

        candidates = [cand_a, cand_b, cand_c]
        candidates.sort(key=lambda c: c.feasibilityScore, reverse=True)
        if candidates[0].feasibilityScore > candidates[1].feasibilityScore:
            candidates[0].isBestChoice = True

        return CandidateWindowsResponse(
            candidates=candidates,
            disclaimer=SAFETY_DISCLAIMER
        )

    @staticmethod
    def persist_evaluation_result(
        db: Session,
        block_id: int,
        evaluation: EvaluationResponse,
        scenario_id: Optional[int] = None
    ) -> SchedulingEvaluation:
        """Persists evaluation results into PostgreSQL database."""
        timestamp = int(datetime.now(timezone.utc).timestamp())
        eval_model = SchedulingEvaluation(
            evaluation_id=f"EVAL-{timestamp}",
            maintenance_block_id=block_id,
            scenario_id=scenario_id,
            status=evaluation.status,
            feasibility_score=evaluation.feasibility_score,
            total_delay_minutes=evaluation.total_delay_minutes,
            impacted_trains_count=len(evaluation.impacted_trains),
            impacted_trains_data=[t.model_dump() for t in evaluation.impacted_trains],
            draft_collisions_data=[d.model_dump() for d in evaluation.draft_collisions],
            summary=evaluation.summary,
            safety_disclaimer=evaluation.disclaimer,
        )
        db.add(eval_model)
        db.commit()
        db.refresh(eval_model)
        return eval_model


scheduling_service = SchedulingService()
