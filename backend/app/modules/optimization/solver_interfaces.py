"""Optimization Solver Architectural Foundations.

Defines decision variables, constraints, objective function interfaces, and explainability schemas.
Prepares the platform for OR-Tools / MIP integration in the dedicated optimization phase.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field


class DecisionVariable(BaseModel):
    name: str
    var_type: str = "BINARY"  # BINARY, INTEGER, CONTINUOUS
    lower_bound: float = 0.0
    upper_bound: float = 1.0
    description: str


class HardConstraint(BaseModel):
    constraint_id: str
    name: str
    description: str
    satisfied: bool = True
    violation_details: Optional[str] = None


class SoftConstraint(BaseModel):
    constraint_id: str
    name: str
    description: str
    weight: float = 1.0
    penalty_incurred: float = 0.0


class ObjectiveFunction(BaseModel):
    name: str = "Minimize Disruption Delay and Maximize Maintenance Window"
    direction: str = "MINIMIZE"
    components: Dict[str, float] = Field(
        default={
            "express_delay_weight": 2.5,
            "passenger_delay_weight": 1.5,
            "freight_delay_weight": 0.5,
            "duration_achievement_weight": -1.0,
        }
    )


class SolverResultSchema(BaseModel):
    status: str  # OPTIMAL, FEASIBLE, INFEASIBLE
    solver_algorithm: str = "Deterministic Heuristic / Pre-MIP Interface"
    objective_value: float
    selected_window_start: str
    selected_window_end: str
    duration_minutes: int
    feasibility_score: int
    cumulative_delay_minutes: int
    hard_constraints_satisfied: bool
    soft_penalties_total: float
    explainability_log: List[str] = []
    disclaimer: str = "SIMULATED SCHEDULING PREVIEW — NOT AN OPERATIONAL AUTHORIZATION"


class BaseOptimizationSolver(ABC):
    @abstractmethod
    def define_variables(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> List[DecisionVariable]:
        pass

    @abstractmethod
    def evaluate_constraints(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> Tuple[List[HardConstraint], List[SoftConstraint]]:
        pass

    @abstractmethod
    def solve(self, draft: Dict[str, Any], trains: List[Dict[str, Any]]) -> SolverResultSchema:
        pass
