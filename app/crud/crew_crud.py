from sqlalchemy.orm import Session
from app.models.crew import Crew


def create_crew(
    db: Session,
    first_name: str,
    last_name: str,
    employee_id: str = None,
) -> Crew:
    crew = Crew(first_name=first_name, last_name=last_name, employee_id=employee_id)
    db.add(crew)
    db.commit()
    db.refresh(crew)
    return crew


def get_crew(db: Session, crew_id: int) -> Crew | None:
    return db.query(Crew).filter(Crew.id == crew_id).first()


def get_crew_by_employee_id(db: Session, employee_id: str) -> Crew | None:
    return db.query(Crew).filter(Crew.employee_id == employee_id).first()


def get_all_crew(db: Session, active_only: bool = True) -> list[Crew]:
    query = db.query(Crew)
    if active_only:
        query = query.filter(Crew.is_active == True)  # noqa: E712
    return query.order_by(Crew.last_name, Crew.first_name).all()


def update_crew(
    db: Session,
    crew_id: int,
    first_name: str = None,
    last_name: str = None,
    employee_id: str = None,
    is_active: bool = None,
) -> Crew | None:
    crew = get_crew(db, crew_id)
    if not crew:
        return None
    if first_name is not None:
        crew.first_name = first_name
    if last_name is not None:
        crew.last_name = last_name
    if employee_id is not None:
        crew.employee_id = employee_id
    if is_active is not None:
        crew.is_active = is_active
    db.commit()
    db.refresh(crew)
    return crew


def deactivate_crew(db: Session, crew_id: int) -> Crew | None:
    return update_crew(db, crew_id, is_active=False)


def delete_crew(db: Session, crew_id: int) -> Crew | None:
    crew = get_crew(db, crew_id)
    if crew:
        db.delete(crew)
        db.commit()
    return crew
