"""Centralized Objective Function Weights, Normalization Constants & Solver Bounds.

Avoids hardcoded magic weights across the optimization engine and documents exact
scaling units so increasing any penalty weight behaves monotonically as expected.
"""

from pydantic import BaseModel, Field

# Normalization reference constants (converting heterogeneous units into [0.0, 1.0+] dimensionless ratios)
DELAY_NORM_REF_MINUTES = 120.0          # 2 hours cumulative delay = 1.0 normalized unit
AFFECTED_TRAINS_NORM_REF = 10.0         # 10 impacted trains = 1.0 normalized unit
MAINTENANCE_CONFLICT_NORM_REF = 1.0     # 1 overlapping existing block = 1.0 normalized unit
DEVIATION_NORM_REF_MINUTES = 720.0      # 12 hours cyclic shift from requested start = 1.0 unit
PRIORITY_URGENCY_NORM_REF = 3.0         # High=3, Medium=2, Low=1
SCHEDULE_CHANGE_NORM_REF = 1.0          # Binary deviation indicator (0 if exact requested slot, 1 if shifted)

CP_SAT_COST_SCALE = 1000                # Integer multiplier for CP-SAT linear objective


class ObjectiveWeightsConfig(BaseModel):
    w1_train_delay: float = Field(default=3.0, ge=0.0, le=10.0, description="Weight for normalized cumulative train delay")
    w2_affected_trains: float = Field(default=2.0, ge=0.0, le=10.0, description="Weight for normalized number of impacted trains")
    w3_maintenance_conflict: float = Field(default=4.0, ge=0.0, le=10.0, description="Weight for overlapping/adjacent maintenance block penalties")
    w4_requested_time_deviation: float = Field(default=1.0, ge=0.0, le=10.0, description="Weight for cyclic time shift away from requested window")
    w5_priority_penalty: float = Field(default=1.5, ge=0.0, le=10.0, description="Weight for unscheduled or penalized high-priority tasks")
    w6_schedule_change: float = Field(default=0.5, ge=0.0, le=10.0, description="Weight for departing from baseline schedule")


class SolverExecutionLimits(BaseModel):
    time_limit_seconds: float = Field(default=5.0, ge=0.5, le=30.0)
    granularity_minutes: int = Field(default=30, ge=15, le=120)
    max_candidates_per_task: int = Field(default=24, ge=3, le=48)
    max_tasks_per_request: int = Field(default=10, ge=1, le=20)
    num_search_workers: int = Field(default=1, ge=1, le=4, description="Deterministic 1 worker by default for reproducibility")
    random_seed: int = Field(default=42)
