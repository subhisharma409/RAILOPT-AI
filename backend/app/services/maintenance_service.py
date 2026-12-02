"""Maintenance service for maintenance blocks and possessions management."""

from typing import List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from backend.app.models.maintenance_block import MaintenanceBlock
from backend.app.schemas.maintenance import MaintenanceBlockCreate, MaintenanceBlockUpdate
from backend.app.services.time_service import calculate_duration_minutes

DEFAULT_DRAFTS_DATA = [
    {
        "block_code": "BLK-NDLS-GZB-01",
        "title": "GZB Track Tamping & Alignment",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "track_section_id": "SEC-NDLS-GZB-UP",
        "direction": "UP",
        "maintenance_type": "Ballast Tamping",
        "start_time": "01:00",
        "end_time": "04:00",
        "requested_duration_minutes": 180,
        "priority": "High",
        "preferred_alternative": "LOOP-GZB-01",
        "description": "Scheduled deep ballast tamping on UP line between km 12.0 and 18.5",
        "notes": "Requires OHE power cutoff coordination",
        "status": "DRAFT",
    },
    {
        "block_code": "BLK-GZB-CNB-02",
        "title": "OHE Mast Inspection Aligarh",
        "corridor_name": "Northern Corridor (NDLS - CNB)",
        "track_section_id": "SEC-GZB-CNB-DN",
        "direction": "DN",
        "maintenance_type": "OHE Maintenance",
        "start_time": "12:00",
        "end_time": "14:30",
        "requested_duration_minutes": 150,
        "priority": "Medium",
        "preferred_alternative": "LOOP-ALJN-02",
        "description": "Cantilever assembly inspection and contact wire wear measurement",
        "notes": "Tower wagon required",
        "status": "DRAFT",
    },
]


class MaintenanceService:
    @staticmethod
    def seed_defaults_if_empty(db: Session) -> None:
        count = db.execute(select(func.count(MaintenanceBlock.id))).scalar()
        if count == 0:
            for d in DEFAULT_DRAFTS_DATA:
                block = MaintenanceBlock(
                    block_code=d["block_code"],
                    title=d["title"],
                    corridor_name=d["corridor_name"],
                    track_section_id=d["track_section_id"],
                    direction=d["direction"],
                    maintenance_type=d["maintenance_type"],
                    start_time=d["start_time"],
                    end_time=d["end_time"],
                    requested_duration_minutes=d["requested_duration_minutes"],
                    priority=d["priority"],
                    preferred_alternative=d["preferred_alternative"],
                    description=d["description"],
                    notes=d["notes"],
                    status=d["status"],
                )
                db.add(block)
            db.commit()

    @staticmethod
    def list_blocks(
        db: Session,
        track_section_id: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[MaintenanceBlock]:
        MaintenanceService.seed_defaults_if_empty(db)
        query = db.query(MaintenanceBlock)
        if track_section_id:
            query = query.filter(MaintenanceBlock.track_section_id == track_section_id)
        if status:
            query = query.filter(MaintenanceBlock.status == status)
        return query.order_by(MaintenanceBlock.id.asc()).all()

    @staticmethod
    def get_block_by_id_or_code(identifier: str, db: Session) -> Optional[MaintenanceBlock]:
        MaintenanceService.seed_defaults_if_empty(db)
        if identifier.isdigit():
            block = db.query(MaintenanceBlock).filter(MaintenanceBlock.id == int(identifier)).first()
            if block:
                return block
        return db.query(MaintenanceBlock).filter(MaintenanceBlock.block_code == identifier).first()

    @staticmethod
    def create_block(data: MaintenanceBlockCreate, db: Session, user_id: Optional[int] = None) -> MaintenanceBlock:
        bcode = data.block_code or f"BLK-{int(datetime.now(timezone.utc).timestamp())}"
        dur = data.requested_duration_minutes
        if not dur or dur <= 0:
            dur = calculate_duration_minutes(data.start_time, data.end_time) or 180

        block = MaintenanceBlock(
            block_code=bcode,
            title=data.title,
            corridor_name=data.corridor_name,
            track_section_id=data.track_section_id,
            direction=data.direction,
            maintenance_type=data.maintenance_type,
            start_time=data.start_time,
            end_time=data.end_time,
            requested_duration_minutes=dur,
            priority=data.priority,
            preferred_alternative=data.preferred_alternative,
            description=data.description,
            notes=data.notes,
            status="DRAFT",
            created_by_id=user_id,
        )
        db.add(block)
        db.commit()
        db.refresh(block)
        return block

    @staticmethod
    def update_block(block: MaintenanceBlock, data: MaintenanceBlockUpdate, db: Session) -> MaintenanceBlock:
        for field, value in data.model_dump(exclude_unset=True).items():
            if value is not None:
                setattr(block, field, value)
        block.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(block)
        return block

    @staticmethod
    def delete_block(block: MaintenanceBlock, db: Session) -> bool:
        db.delete(block)
        db.commit()
        return True

    @staticmethod
    def reset_to_defaults(db: Session) -> List[MaintenanceBlock]:
        db.query(MaintenanceBlock).delete()
        db.commit()
        MaintenanceService.seed_defaults_if_empty(db)
        return MaintenanceService.list_blocks(db)


maintenance_service = MaintenanceService()
