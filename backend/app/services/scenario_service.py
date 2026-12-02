"""Scenario service for timetable scenarios persistence and management."""

from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from backend.app.models.scenario import Scenario
from backend.app.models.train import Train
from backend.app.schemas.scenario import ScenarioCreate, ScenarioUpdate, ScenarioSummary, ScenarioDetail


DEFAULT_SCENARIOS_DATA = [
    {
        "scenario_id": "SCEN-01",
        "name": "Northern Corridor Peak Timetable",
        "description": "Dense mixed-traffic timetable across NDLS-GZB-CNB corridor with premium express and commuter trains.",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "is_default": True,
        "is_custom": False,
        "trains": [
            { "train_number": "12001", "train_name": "Shatabdi Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "06:00", "arrival_time": "10:30", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "12002", "train_name": "Bhopal Shatabdi", "category": "Express", "origin": "CNB", "destination": "NDLS", "priority": "High", "departure_time": "14:40", "arrival_time": "19:15", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "12423", "train_name": "Rajdhani Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "16:55", "arrival_time": "20:45", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "12424", "train_name": "Dibrugarh Rajdhani", "category": "Express", "origin": "CNB", "destination": "NDLS", "priority": "High", "departure_time": "08:30", "arrival_time": "12:20", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "22436", "train_name": "Vande Bharat Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "06:00", "arrival_time": "14:00", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "22435", "train_name": "Vande Bharat Return", "category": "Express", "origin": "CNB", "destination": "NDLS", "priority": "High", "departure_time": "15:00", "arrival_time": "23:00", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "12301", "train_name": "Howrah Rajdhani", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "16:50", "arrival_time": "21:30", "track_section": "SEC-GZB-CNB-UP", "direction": "UP" },
            { "train_number": "12302", "train_name": "Howrah Rajdhani Return", "category": "Express", "origin": "CNB", "destination": "NDLS", "priority": "High", "departure_time": "04:10", "arrival_time": "09:55", "track_section": "SEC-NDLS-GZB-DN", "direction": "DN" },
            { "train_number": "14217", "train_name": "Unchahar Express", "category": "Passenger", "origin": "CNB", "destination": "NDLS", "priority": "Medium", "departure_time": "05:30", "arrival_time": "14:15", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "14218", "train_name": "Unchahar Express Up", "category": "Passenger", "origin": "NDLS", "destination": "CNB", "priority": "Medium", "departure_time": "21:10", "arrival_time": "05:40", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "64581", "train_name": "Ghaziabad Shuttle 1", "category": "Passenger", "origin": "NDLS", "destination": "GZB", "priority": "Low", "departure_time": "08:15", "arrival_time": "09:20", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "64582", "train_name": "Ghaziabad Shuttle Return", "category": "Passenger", "origin": "GZB", "destination": "NDLS", "priority": "Low", "departure_time": "09:40", "arrival_time": "10:45", "track_section": "SEC-NDLS-GZB-DN", "direction": "DN" },
            { "train_number": "64583", "train_name": "Aligarh MEMU Express", "category": "Passenger", "origin": "NDLS", "destination": "GZB", "priority": "Medium", "departure_time": "12:00", "arrival_time": "13:10", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "64584", "train_name": "Aligarh MEMU Return", "category": "Passenger", "origin": "GZB", "destination": "NDLS", "priority": "Medium", "departure_time": "13:30", "arrival_time": "14:40", "track_section": "SEC-NDLS-GZB-DN", "direction": "DN" },
            { "train_number": "64585", "train_name": "Delhi Evening Commuter", "category": "Passenger", "origin": "NDLS", "destination": "GZB", "priority": "Low", "departure_time": "18:00", "arrival_time": "19:10", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "64586", "train_name": "Delhi Night Commuter", "category": "Passenger", "origin": "GZB", "destination": "NDLS", "priority": "Low", "departure_time": "19:40", "arrival_time": "20:50", "track_section": "SEC-NDLS-GZB-DN", "direction": "DN" },
            { "train_number": "FR-801", "train_name": "Automobile Carrier", "category": "Freight", "origin": "GZB", "destination": "CNB", "priority": "Low", "departure_time": "01:30", "arrival_time": "05:30", "track_section": "SEC-GZB-CNB-UP", "direction": "UP" },
            { "train_number": "FR-802", "train_name": "Container Freight", "category": "Freight", "origin": "CNB", "destination": "GZB", "priority": "Low", "departure_time": "02:15", "arrival_time": "06:45", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "FR-803", "train_name": "Thermal Coal Rake A", "category": "Freight", "origin": "NDLS", "destination": "CNB", "priority": "Medium", "departure_time": "23:15", "arrival_time": "04:30", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "FR-804", "train_name": "Grain Special Goods", "category": "Freight", "origin": "CNB", "destination": "NDLS", "priority": "Low", "departure_time": "10:00", "arrival_time": "15:20", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "FR-805", "train_name": "POL Oil Tanker", "category": "Freight", "origin": "GZB", "destination": "CNB", "priority": "Medium", "departure_time": "22:00", "arrival_time": "03:10", "track_section": "SEC-GZB-CNB-UP", "direction": "UP" },
            { "train_number": "FR-806", "train_name": "Steel Rake Express", "category": "Freight", "origin": "CNB", "destination": "GZB", "priority": "Low", "departure_time": "11:45", "arrival_time": "17:15", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "SP-901", "train_name": "Track Recording Car", "category": "Special", "origin": "NDLS", "destination": "GZB", "priority": "High", "departure_time": "11:15", "arrival_time": "12:30", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "SP-902", "train_name": "OHE Tower Wagon", "category": "Special", "origin": "GZB", "destination": "CNB", "priority": "Medium", "departure_time": "13:45", "arrival_time": "16:00", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
        ]
    },
    {
        "scenario_id": "SCEN-02",
        "name": "Night Freight Priority Corridor",
        "description": "Heavy nocturnal freight traffic configuration with dedicated windows for heavy haul rakes.",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "is_default": True,
        "is_custom": False,
        "trains": [
            { "train_number": "12001", "train_name": "Shatabdi Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "06:00", "arrival_time": "10:30", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "12002", "train_name": "Bhopal Shatabdi", "category": "Express", "origin": "CNB", "destination": "NDLS", "priority": "High", "departure_time": "14:40", "arrival_time": "19:15", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" },
            { "train_number": "FR-910", "train_name": "Heavy Haul Coal 1", "category": "Freight", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "00:30", "arrival_time": "04:45", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "FR-911", "train_name": "Heavy Haul Coal 2", "category": "Freight", "origin": "GZB", "destination": "CNB", "priority": "High", "departure_time": "01:15", "arrival_time": "05:30", "track_section": "SEC-GZB-CNB-UP", "direction": "UP" },
            { "train_number": "FR-912", "train_name": "Container Rake Express", "category": "Freight", "origin": "CNB", "destination": "NDLS", "priority": "Medium", "departure_time": "02:00", "arrival_time": "07:15", "track_section": "SEC-GZB-CNB-DN", "direction": "DN" }
        ]
    },
    {
        "scenario_id": "SCEN-03",
        "name": "Weekend Maintenance Corridor",
        "description": "Reduced passenger service schedule designed for major civil engineering and OHE maintenance blocks.",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "is_default": True,
        "is_custom": False,
        "trains": [
            { "train_number": "12001", "train_name": "Shatabdi Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "06:00", "arrival_time": "10:30", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "12423", "train_name": "Rajdhani Express", "category": "Express", "origin": "NDLS", "destination": "CNB", "priority": "High", "departure_time": "16:55", "arrival_time": "20:45", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" },
            { "train_number": "64581", "train_name": "Ghaziabad Shuttle", "category": "Passenger", "origin": "NDLS", "destination": "GZB", "priority": "Low", "departure_time": "09:15", "arrival_time": "10:25", "track_section": "SEC-NDLS-GZB-UP", "direction": "UP" }
        ]
    }
]


class ScenarioService:
    @staticmethod
    def seed_defaults_if_empty(db: Session) -> None:
        """Seeds baseline scenarios into the database if none exist."""
        existing = db.execute(select(func.count(Scenario.id))).scalar()
        if existing == 0:
            for sdata in DEFAULT_SCENARIOS_DATA:
                trains_data = sdata.get("trains", [])
                scenario = Scenario(
                    scenario_id=sdata["scenario_id"],
                    name=sdata["name"],
                    description=sdata["description"],
                    corridor_name=sdata["corridor_name"],
                    is_default=sdata["is_default"],
                    is_custom=sdata["is_custom"],
                )
                db.add(scenario)
                db.flush()

                for tdata in trains_data:
                    train = Train(
                        train_id=f"t-{tdata['train_number']}-{scenario.id}",
                        scenario_id=scenario.id,
                        train_number=tdata["train_number"],
                        train_name=tdata["train_name"],
                        category=tdata["category"],
                        origin=tdata["origin"],
                        destination=tdata["destination"],
                        priority=tdata["priority"],
                        departure_time=tdata["departure_time"],
                        arrival_time=tdata["arrival_time"],
                        track_section=tdata["track_section"],
                        direction=tdata["direction"],
                        status="SCHEDULED",
                    )
                    db.add(train)
            db.commit()

    @staticmethod
    def list_scenarios(db: Session) -> List[ScenarioSummary]:
        ScenarioService.seed_defaults_if_empty(db)
        scenarios = db.query(Scenario).order_by(Scenario.id.asc()).all()
        results = []
        for s in scenarios:
            count = db.query(func.count(Train.id)).filter(Train.scenario_id == s.id).scalar() or 0
            results.append(
                ScenarioSummary(
                    id=s.id,
                    scenario_id=s.scenario_id,
                    name=s.name,
                    description=s.description,
                    corridor_name=s.corridor_name,
                    is_default=s.is_default,
                    is_custom=s.is_custom,
                    train_count=count,
                    created_at=s.created_at,
                    updated_at=s.updated_at,
                )
            )
        return results

    @staticmethod
    def get_scenario_by_id_or_code(identifier: str, db: Session) -> Optional[Scenario]:
        ScenarioService.seed_defaults_if_empty(db)
        if identifier.isdigit():
            scenario = db.query(Scenario).filter(Scenario.id == int(identifier)).first()
            if scenario:
                return scenario
        return db.query(Scenario).filter(Scenario.scenario_id == identifier).first()

    @staticmethod
    def create_scenario(data: ScenarioCreate, db: Session, user_id: Optional[int] = None) -> Scenario:
        scenario_code = data.scenario_id or f"SCEN-{int(datetime.now(timezone.utc).timestamp())}"
        scenario = Scenario(
            scenario_id=scenario_code,
            name=data.name,
            description=data.description,
            corridor_name=data.corridor_name,
            is_default=False,
            is_custom=True,
            created_by_id=user_id,
        )
        db.add(scenario)
        db.flush()

        if data.trains:
            for tdata in data.trains:
                t = Train(
                    train_id=tdata.train_id or f"train-{tdata.train_number}-{int(datetime.now(timezone.utc).timestamp())}",
                    scenario_id=scenario.id,
                    train_number=tdata.train_number,
                    train_name=tdata.train_name,
                    category=tdata.category,
                    origin=tdata.origin,
                    destination=tdata.destination,
                    priority=tdata.priority,
                    departure_time=tdata.departure_time,
                    arrival_time=tdata.arrival_time,
                    track_section=tdata.track_section,
                    direction=tdata.direction,
                    status=tdata.status,
                )
                db.add(t)

        db.commit()
        db.refresh(scenario)
        return scenario

    @staticmethod
    def update_scenario(scenario: Scenario, data: ScenarioUpdate, db: Session) -> Scenario:
        if data.name is not None:
            scenario.name = data.name
        if data.description is not None:
            scenario.description = data.description
        if data.corridor_name is not None:
            scenario.corridor_name = data.corridor_name
        scenario.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(scenario)
        return scenario

    @staticmethod
    def delete_scenario(scenario: Scenario, db: Session) -> bool:
        if scenario.is_default:
            return False
        db.delete(scenario)
        db.commit()
        return True

    @staticmethod
    def duplicate_scenario(scenario: Scenario, db: Session, user_id: Optional[int] = None) -> Scenario:
        timestamp = int(datetime.now(timezone.utc).timestamp())
        dup_code = f"SCEN-COPY-{str(timestamp)[-6:]}"
        dup_scenario = Scenario(
            scenario_id=dup_code,
            name=f"{scenario.name} (Copy)",
            description=scenario.description,
            corridor_name=scenario.corridor_name,
            is_default=False,
            is_custom=True,
            created_by_id=user_id,
        )
        db.add(dup_scenario)
        db.flush()

        # Copy trains
        trains = db.query(Train).filter(Train.scenario_id == scenario.id).all()
        for idx, t in enumerate(trains):
            dup_train = Train(
                train_id=f"t-{t.train_number}-{dup_scenario.id}-{idx}",
                scenario_id=dup_scenario.id,
                train_number=t.train_number,
                train_name=t.train_name,
                category=t.category,
                origin=t.origin,
                destination=t.destination,
                priority=t.priority,
                departure_time=t.departure_time,
                arrival_time=t.arrival_time,
                track_section=t.track_section,
                direction=t.direction,
                status=t.status,
            )
            db.add(dup_train)

        db.commit()
        db.refresh(dup_scenario)
        return dup_scenario

    @staticmethod
    def reset_to_defaults(db: Session) -> List[ScenarioSummary]:
        """Clears all scenarios and reseeds default scenarios."""
        db.query(Scenario).delete()
        db.commit()
        ScenarioService.seed_defaults_if_empty(db)
        return ScenarioService.list_scenarios(db)


scenario_service = ScenarioService()
