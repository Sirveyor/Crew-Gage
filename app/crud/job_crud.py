from datetime import date
from sqlalchemy.orm import Session
from app.models.job import Job


def create_job(
    db: Session,
    job_number: str,
    work_date: date,
    client_name: str = None,
    job_type: str = None,
    is_profitable: bool = None,
    notes: str = None,
) -> Job:
    job = Job(
        job_number=job_number,
        work_date=work_date,
        client_name=client_name,
        job_type=job_type,
        is_profitable=is_profitable,
        notes=notes,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: int) -> Job | None:
    return db.query(Job).filter(Job.id == job_id).first()


def get_job_by_number(db: Session, job_number: str) -> Job | None:
    return db.query(Job).filter(Job.job_number == job_number).first()


def get_jobs(
    db: Session,
    start_date: date = None,
    end_date: date = None,
) -> list[Job]:
    query = db.query(Job)
    if start_date:
        query = query.filter(Job.work_date >= start_date)
    if end_date:
        query = query.filter(Job.work_date <= end_date)
    return query.order_by(Job.work_date.desc()).all()


def update_job(
    db: Session,
    job_id: int,
    job_number: str = None,
    work_date: date = None,
    client_name: str = None,
    job_type: str = None,
    is_profitable: bool = None,
    notes: str = None,
) -> Job | None:
    job = get_job(db, job_id)
    if not job:
        return None
    if job_number is not None:
        job.job_number = job_number
    if work_date is not None:
        job.work_date = work_date
    if client_name is not None:
        job.client_name = client_name
    if job_type is not None:
        job.job_type = job_type
    if is_profitable is not None:
        job.is_profitable = is_profitable
    if notes is not None:
        job.notes = notes
    db.commit()
    db.refresh(job)
    return job


def delete_job(db: Session, job_id: int) -> Job | None:
    job = get_job(db, job_id)
    if job:
        db.delete(job)
        db.commit()
    return job
