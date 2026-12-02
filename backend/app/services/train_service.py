"""Train service for timetable train persistence, querying, and bulk imports."""

from typing import List, Optional, Tuple
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, or_, func
from backend.app.models.train import Train
from backend.app.models.scenario import Scenario
from backend.app.schemas.train import TrainCreate, TrainUpdate, TrainBulkImportRequest, TrainBulkImportResponse
from backend.app.services.time_service import time_to_minutes


class TrainService:
    @staticmethod
    def list_trains(
        db: Session,
        scenario_id: int,
        search: Optional[str] = None,
        category: Optional[str] = None,
        direction: Optional[str] = None,
        priority: Optional[str] = None,
        track_section: Optional[str] = None,
        sort_by: str = "departure_time",
        sort_order: str = "asc",
    ) -> List[Train]:
        query = db.query(Train).filter(Train.scenario_id == scenario_id)

        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            query = query.filter(
                or_(
                    func.lower(Train.train_number).like(term),
                    func.lower(Train.train_name).like(term)
                )
            )

        if category and category.upper() != "ALL":
            query = query.filter(Train.category.ilike(category))

        if direction and direction.upper() != "ALL":
            query = query.filter(Train.direction.ilike(direction))

        if priority and priority.upper() != "ALL":
            query = query.filter(Train.priority.ilike(priority))

        if track_section and track_section.upper() != "ALL":
            query = query.filter(Train.track_section == track_section)

        trains = query.all()

        # In-memory sorting for robust time sorting (HH:MM)
        reverse = (sort_order.lower() == "desc")
        if sort_by in ("departure_time", "arrival_time"):
            trains.sort(key=lambda t: time_to_minutes(getattr(t, sort_by)) or 0, reverse=reverse)
        elif sort_by == "priority":
            rank = {"High": 3, "Medium": 2, "Low": 1}
            trains.sort(key=lambda t: rank.get(t.priority, 0), reverse=reverse)
        elif hasattr(Train, sort_by):
            trains.sort(key=lambda t: str(getattr(t, sort_by, "")).lower(), reverse=reverse)

        return trains

    @staticmethod
    def get_train_by_id(db: Session, train_id: int) -> Optional[Train]:
        return db.query(Train).filter(Train.id == train_id).first()

    @staticmethod
    def create_train(db: Session, scenario_id: int, data: TrainCreate) -> Train:
        # Check duplicate train number within scenario
        existing = db.query(Train).filter(
            Train.scenario_id == scenario_id,
            Train.train_number == data.train_number
        ).first()
        if existing:
            raise ValueError(f"Train number '{data.train_number}' already exists in this scenario")

        tid = data.train_id or f"train-{data.train_number}-{int(datetime.now(timezone.utc).timestamp())}"
        train = Train(
            train_id=tid,
            scenario_id=scenario_id,
            train_number=data.train_number,
            train_name=data.train_name,
            category=data.category,
            origin=data.origin,
            destination=data.destination,
            priority=data.priority,
            departure_time=data.departure_time,
            arrival_time=data.arrival_time,
            track_section=data.track_section,
            direction=data.direction,
            status=data.status,
        )
        db.add(train)
        db.commit()
        db.refresh(train)
        return train

    @staticmethod
    def update_train(db: Session, train: Train, data: TrainUpdate) -> Train:
        for field, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(train, field, value)
        train.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(train)
        return train

    @staticmethod
    def delete_train(db: Session, train: Train) -> bool:
        db.delete(train)
        db.commit()
        return True

    @staticmethod
    def bulk_import_trains(
        db: Session,
        scenario_id: int,
        req: TrainBulkImportRequest
    ) -> TrainBulkImportResponse:
        warnings = []
        if req.replace_existing:
            db.query(Train).filter(Train.scenario_id == scenario_id).delete()
            db.flush()

        existing_train_numbers = {
            t.train_number for t in db.query(Train.train_number).filter(Train.scenario_id == scenario_id).all()
        }

        imported_count = 0
        timestamp = int(datetime.now(timezone.utc).timestamp())

        for idx, tdata in enumerate(req.trains):
            if tdata.train_number in existing_train_numbers:
                warnings.append(f"Train number '{tdata.train_number}' already exists; skipped.")
                continue

            existing_train_numbers.add(tdata.train_number)
            tid = tdata.train_id or f"train-{tdata.train_number}-{timestamp}-{idx}"
            train = Train(
                train_id=tid,
                scenario_id=scenario_id,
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
            db.add(train)
            imported_count += 1

        db.commit()
        total = db.query(func.count(Train.id)).filter(Train.scenario_id == scenario_id).scalar() or 0
        return TrainBulkImportResponse(
            imported_count=imported_count,
            total_trains=total,
            warnings=warnings
        )


train_service = TrainService()
