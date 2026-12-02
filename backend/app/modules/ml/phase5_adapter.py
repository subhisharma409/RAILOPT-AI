"""Safe Phase 6 ML -> Phase 5 Constraint-Based Optimization Integration Adapter.

Strictly advisory & soft-objective only:
- NEVER overrides or bypasses Phase 5 hard constraints (HC-DUR, HC-SEC, HC-OVERLAP, etc.).
- Gracefully falls back when no ACTIVE ML model exists.
- Attaches model provenance, empirical uncertainty bounds, and classification badges.
"""

from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd

from sqlalchemy.orm import Session
from backend.app.modules.ml.artifact_security import ArtifactSecurityError, load_verified_artifact
from backend.app.modules.ml.feature_engineering import add_cyclical_time_features
from backend.app.modules.ml.registry_service import get_active_model
from backend.app.modules.optimization.impact_evaluator import CandidateEvaluationResult
from backend.app.modules.optimization.objective_config import CP_SAT_COST_SCALE, DELAY_NORM_REF_MINUTES
from backend.app.services.time_service import time_to_minutes

SAFETY_DISCLAIMER = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class Phase5AIAdapter:
    """Evaluates feasible optimization candidate slots with promoted Phase 6 ML models."""

    def __init__(self, db: Session, ai_delay_weight: float = 0.5, ai_risk_weight: float = 0.5):
        self.db = db
        self.ai_delay_weight = float(max(0.0, min(3.0, ai_delay_weight)))
        self.ai_risk_weight = float(max(0.0, min(3.0, ai_risk_weight)))
        self.models_used: List[Dict[str, str]] = []
        self.warnings: List[str] = []
        self.candidates_scored: int = 0
        self.slot_insights: List[Dict[str, Any]] = []

        self._impact_model = None
        self._impact_bundle = None
        self._density_model = None
        self._density_bundle = None

        self._load_active_models()

    def _load_active_models(self) -> None:
        m_imp = get_active_model(self.db, "MAINTENANCE_IMPACT")
        if m_imp:
            try:
                self._impact_bundle = load_verified_artifact(m_imp.artifact_path, m_imp.artifact_sha256)
                self._impact_model = m_imp
                self.models_used.append(
                    {
                        "task_type": "MAINTENANCE_IMPACT",
                        "model_uid": m_imp.model_uid,
                        "algorithm_name": m_imp.algorithm_name,
                        "classification_badge": m_imp.classification_badge,
                    }
                )
            except ArtifactSecurityError as exc:
                self.warnings.append(f"MAINTENANCE_IMPACT artifact failed integrity check: {exc}")

        m_den = get_active_model(self.db, "TRAFFIC_DENSITY")
        if m_den:
            try:
                self._density_bundle = load_verified_artifact(m_den.artifact_path, m_den.artifact_sha256)
                self._density_model = m_den
                self.models_used.append(
                    {
                        "task_type": "TRAFFIC_DENSITY",
                        "model_uid": m_den.model_uid,
                        "algorithm_name": m_den.algorithm_name,
                        "classification_badge": m_den.classification_badge,
                    }
                )
            except ArtifactSecurityError as exc:
                self.warnings.append(f"TRAFFIC_DENSITY artifact failed integrity check: {exc}")

        if not self._impact_model and not self._density_model:
            self.warnings.append(
                "No ACTIVE MAINTENANCE_IMPACT or TRAFFIC_DENSITY ML models promoted; optimization fell back to Phase 5 baseline heuristics."
            )

    @property
    def has_active_models(self) -> bool:
        return bool(self._impact_bundle or self._density_bundle)

    def apply_soft_adjustment(self, ev: CandidateEvaluationResult) -> None:
        """Applies soft-objective AI penalty to FEASIBLE candidates only. Hard constraints remain inviolable."""
        if not ev.is_feasible or not self.has_active_models:
            return

        start_m = time_to_minutes(ev.slot.start_time) or 0
        start_hr = (start_m // 60) % 24
        is_peak = 1 if (6 <= start_hr <= 10 or 16 <= start_hr <= 21) else 0
        dow = 2

        ai_delay_pred = float(ev.estimated_delay_minutes)
        ai_delay_bounds = [ai_delay_pred, ai_delay_pred]
        ai_density_pred = float(ev.affected_trains_count)

        if self._impact_bundle:
            row = pd.DataFrame(
                [
                    {
                        "track_section_id": ev.slot.track_section_id,
                        "start_hour": start_hr,
                        "duration_minutes": ev.slot.duration_minutes,
                        "is_peak_hour": is_peak,
                        "scheduled_trains_in_window": ev.affected_trains_count,
                        "high_priority_trains_in_window": ev.affected_high_priority_count,
                        "existing_blocks_overlap": ev.existing_block_conflicts_count,
                        "historical_section_density": round(max(0.5, ev.affected_trains_count * 1.15), 2),
                        "hour": start_hr,
                    }
                ]
            )
            row = add_cyclical_time_features(row)
            fcols = self._impact_bundle["feature_cols"]
            ai_delay_pred = round(max(0.0, float(self._impact_bundle["pipeline"].predict(row[fcols])[0])), 2)
            rq = self._impact_bundle.get("residual_quantiles") or {"q10": -15.0, "q90": 15.0}
            ai_delay_bounds = [
                round(max(0.0, ai_delay_pred + rq["q10"]), 2),
                round(max(ai_delay_pred, ai_delay_pred + rq["q90"]), 2),
            ]

        if self._density_bundle:
            d_row = pd.DataFrame(
                [
                    {
                        "track_section": ev.slot.track_section_id,
                        "hour": start_hr,
                        "day_of_week": dow,
                        "is_weekend": 0,
                        "lag_1": float(max(1, ev.affected_trains_count)),
                        "lag_2": float(max(1, ev.affected_trains_count)),
                        "lag_prev_day": float(max(1.5, ev.affected_trains_count)),
                        "rolling_mean_4": float(max(1.0, ev.affected_trains_count)),
                    }
                ]
            )
            d_row = add_cyclical_time_features(d_row)
            dfcols = self._density_bundle["feature_cols"]
            ai_density_pred = round(max(0.0, float(self._density_bundle["pipeline"].predict(d_row[dfcols])[0])), 2)

        ai_penalty = round(
            (ai_delay_pred / DELAY_NORM_REF_MINUTES) * self.ai_delay_weight * 0.5
            + (ai_density_pred / 6.0) * self.ai_risk_weight * 0.25,
            4,
        )

        ev.weighted_components["ai_prediction_penalty"] = ai_penalty
        ev.total_objective_score = round(ev.total_objective_score + ai_penalty, 4)
        ev.integer_cp_sat_cost = max(0, int(round(ev.total_objective_score * CP_SAT_COST_SCALE)))
        ev.soft_penalties["ai_predicted_delay_minutes"] = ai_delay_pred
        ev.soft_penalties["ai_predicted_density"] = ai_density_pred
        ev.soft_penalties["ai_soft_penalty"] = ai_penalty

        self.candidates_scored += 1
        if len(self.slot_insights) < 12:
            self.slot_insights.append(
                {
                    "task_code": ev.slot.task_code,
                    "candidate_code": ev.slot.candidate_code,
                    "start_time": ev.slot.start_time,
                    "end_time": ev.slot.end_time,
                    "ai_predicted_delay_minutes": ai_delay_pred,
                    "ai_delay_interval_80pct": ai_delay_bounds,
                    "ai_predicted_density": ai_density_pred,
                    "ai_soft_penalty": ai_penalty,
                }
            )

    def build_summary(self) -> Dict[str, Any]:
        return {
            "used_ai_predictions": self.has_active_models,
            "status": "APPLIED_SOFT_OBJECTIVE" if self.has_active_models else "FALLBACK_NO_ACTIVE_MODEL",
            "hard_constraints_overridden": False,
            "ai_delay_weight": self.ai_delay_weight,
            "ai_risk_weight": self.ai_risk_weight,
            "models_used": self.models_used,
            "candidates_scored": self.candidates_scored,
            "classification_badge": "SYNTHETIC-DATA-BASED EXPERIMENT" if self.has_active_models else "BASELINE_HEURISTIC",
            "sample_slot_insights": self.slot_insights,
            "warnings": self.warnings,
            "safety_disclaimer": SAFETY_DISCLAIMER,
        }
