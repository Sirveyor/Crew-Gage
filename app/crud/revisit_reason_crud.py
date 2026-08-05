from sqlalchemy.orm import Session
from app.models.revisit_reason import RevisitReason


def create_revisit_reason(
    db: Session,
    name: str,
    description: str = None,
) -> RevisitReason:
    reason = RevisitReason(name=name, description=description)
    db.add(reason)
    db.commit()
    db.refresh(reason)
    return reason


def get_revisit_reason(db: Session, reason_id: int) -> RevisitReason | None:
    return db.query(RevisitReason).filter(RevisitReason.id == reason_id).first()


def get_all_revisit_reasons(db: Session) -> list[RevisitReason]:
    return db.query(RevisitReason).order_by(RevisitReason.name).all()


def delete_revisit_reason(db: Session, reason_id: int) -> RevisitReason | None:
    reason = get_revisit_reason(db, reason_id)
    if reason:
        db.delete(reason)
        db.commit()
    return reason
