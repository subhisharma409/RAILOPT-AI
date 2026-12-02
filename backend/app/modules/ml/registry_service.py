"""Model Registry Governance Service: Listing, Lookup, Explicit Promotion & Archival."""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session

from backend.app.models.ml_model import MLModel
from backend.app.services.auth_service import record_audit_log


def list_models(
    db: Session,
    task_type: Optional[str] = None,
    status: Optional[str] = None,
) -> List[MLModel]:
    query = db.query(MLModel)
    if task_type:
        query = query.filter(MLModel.task_type == task_type.upper().strip())
    if status:
        query = query.filter(MLModel.status == status.upper().strip())
    return query.order_by(MLModel.created_at.desc(), MLModel.id.desc()).all()


def get_model_by_uid(db: Session, model_uid: str) -> Optional[MLModel]:
    return db.query(MLModel).filter(MLModel.model_uid == model_uid).first()


def get_active_model(db: Session, task_type: str) -> Optional[MLModel]:
    return (
        db.query(MLModel)
        .filter(MLModel.task_type == task_type.upper().strip(), MLModel.status == "ACTIVE")
        .order_by(MLModel.promoted_at.desc(), MLModel.id.desc())
        .first()
    )


def promote_model(db: Session, model_uid: str, admin_user_id: Optional[int]) -> MLModel:
    """Explicitly promotes an EVALUATED/ARCHIVED model to ACTIVE for its task_type."""
    model = get_model_by_uid(db, model_uid)
    if not model:
        raise LookupError(f"Model '{model_uid}' not found.")

    previous_active = (
        db.query(MLModel)
        .filter(MLModel.task_type == model.task_type, MLModel.status == "ACTIVE", MLModel.id != model.id)
        .all()
    )
    archived_uids = []
    for prev in previous_active:
        prev.status = "ARCHIVED"
        archived_uids.append(prev.model_uid)

    model.status = "ACTIVE"
    model.promoted_by_id = admin_user_id
    model.promoted_at = datetime.now(timezone.utc)

    record_audit_log(
        db=db,
        action="ML_MODEL_PROMOTED",
        entity_type="ml_models",
        entity_id=model.model_uid,
        user_id=admin_user_id,
        details={
            "task_type": model.task_type,
            "previous_active_archived": archived_uids,
        },
    )
    db.commit()
    db.refresh(model)
    return model


def archive_model(db: Session, model_uid: str, admin_user_id: Optional[int]) -> MLModel:
    """Archives a registered model so it is no longer eligible for active serving."""
    model = get_model_by_uid(db, model_uid)
    if not model:
        raise LookupError(f"Model '{model_uid}' not found.")

    old_status = model.status
    model.status = "ARCHIVED"
    record_audit_log(
        db=db,
        action="ML_MODEL_ARCHIVED",
        entity_type="ml_models",
        entity_id=model.model_uid,
        user_id=admin_user_id,
        details={"task_type": model.task_type, "previous_status": old_status},
    )
    db.commit()
    db.refresh(model)
    return model
