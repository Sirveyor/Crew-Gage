from datetime import date, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.job_evaluation import JobEvaluation

UNSET = object()


def create_evaluation(
    db: Session,
    job_id: int,
    crew_id: int,
    eval_date: date = None,
    revisit_reason_id: int = None,
    worksheet_completed: bool = None,
    sketch_created: bool = None,
    adjacent_corners_located: bool = None,
    sketch_shows_improvements: bool = None,
    building_measured_closed: bool = None,
    traverse_or_checkpoint_used: bool = None,
    closing_error_noted: bool = None,
    closing_error_value: float | None = None,
    boundary_corners_confirmed: bool = None,
    north_observed: bool = None,
    sufficient_pictures: bool = None,
    review_comments: str = None,
) -> JobEvaluation:
    evaluation = JobEvaluation(
        job_id=job_id,
        crew_id=crew_id,
        eval_date=eval_date or date.today(),
        revisit_reason_id=revisit_reason_id,
        worksheet_completed=worksheet_completed,
        sketch_created=sketch_created,
        adjacent_corners_located=adjacent_corners_located,
        sketch_shows_improvements=sketch_shows_improvements,
        building_measured_closed=building_measured_closed,
        traverse_or_checkpoint_used=traverse_or_checkpoint_used,
        closing_error_noted=closing_error_noted,
        closing_error_value=closing_error_value,
        boundary_corners_confirmed=boundary_corners_confirmed,
        north_observed=north_observed,
        sufficient_pictures=sufficient_pictures,
        review_comments=review_comments,
    )
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def get_evaluation(db: Session, eval_id: int) -> JobEvaluation | None:
    return db.query(JobEvaluation).filter(JobEvaluation.id == eval_id).first()


def get_evaluations_by_job(db: Session, job_id: int) -> list[JobEvaluation]:
    return (
        db.query(JobEvaluation)
        .filter(JobEvaluation.job_id == job_id)
        .order_by(JobEvaluation.eval_date)
        .all()
    )


def get_evaluations_by_crew(
    db: Session,
    crew_id: int,
    start_date: date = None,
    end_date: date = None,
) -> list[JobEvaluation]:
    query = db.query(JobEvaluation).filter(JobEvaluation.crew_id == crew_id)
    if start_date:
        query = query.filter(JobEvaluation.eval_date >= start_date)
    if end_date:
        query = query.filter(JobEvaluation.eval_date <= end_date)
    return query.order_by(JobEvaluation.eval_date.desc()).all()


def get_weekly_evaluations(
    db: Session,
    week_start: date,
) -> list[JobEvaluation]:
    """Return all evaluations for the 7-day week beginning on week_start."""
    week_end = week_start + timedelta(days=6)
    return (
        db.query(JobEvaluation)
        .filter(
            JobEvaluation.eval_date >= week_start,
            JobEvaluation.eval_date <= week_end,
        )
        .order_by(JobEvaluation.crew_id, JobEvaluation.eval_date)
        .all()
    )


def get_crew_weekly_average(
    db: Session,
    crew_id: int,
    week_start: date,
) -> float:
    """Return the average score for a crew member over the given week.
    Score is computed via the model property, so we load rows and average."""
    evaluations = get_weekly_evaluations(db, week_start)
    crew_evals = [e for e in evaluations if e.crew_id == crew_id]
    if not crew_evals:
        return 0.0
    return round(sum(e.score for e in crew_evals) / len(crew_evals), 1)


def update_evaluation(
    db: Session,
    eval_id: int,
    job_id: int | object = UNSET,
    crew_id: int | object = UNSET,
    eval_date: date | object = UNSET,
    revisit_reason_id: int | None | object = UNSET,
    worksheet_completed: bool | None | object = UNSET,
    sketch_created: bool | None | object = UNSET,
    adjacent_corners_located: bool | None | object = UNSET,
    sketch_shows_improvements: bool | None | object = UNSET,
    building_measured_closed: bool | None | object = UNSET,
    traverse_or_checkpoint_used: bool | None | object = UNSET,
    closing_error_noted: bool | None | object = UNSET,
    closing_error_value: float | None | object = UNSET,
    boundary_corners_confirmed: bool | None | object = UNSET,
    north_observed: bool | None | object = UNSET,
    sufficient_pictures: bool | None | object = UNSET,
    review_comments: str | None | object = UNSET,
) -> JobEvaluation | None:
    evaluation = get_evaluation(db, eval_id)
    if not evaluation:
        return None
    fields = {
        "job_id": job_id,
        "crew_id": crew_id,
        "eval_date": eval_date,
        "revisit_reason_id": revisit_reason_id,
        "worksheet_completed": worksheet_completed,
        "sketch_created": sketch_created,
        "adjacent_corners_located": adjacent_corners_located,
        "sketch_shows_improvements": sketch_shows_improvements,
        "building_measured_closed": building_measured_closed,
        "traverse_or_checkpoint_used": traverse_or_checkpoint_used,
        "closing_error_noted": closing_error_noted,
        "closing_error_value": closing_error_value,
        "boundary_corners_confirmed": boundary_corners_confirmed,
        "north_observed": north_observed,
        "sufficient_pictures": sufficient_pictures,
        "review_comments": review_comments,
    }
    for field, value in fields.items():
        if value is not UNSET:
            setattr(evaluation, field, value)
    db.commit()
    db.refresh(evaluation)
    return evaluation


def delete_evaluation(db: Session, eval_id: int) -> JobEvaluation | None:
    evaluation = get_evaluation(db, eval_id)
    if evaluation:
        db.delete(evaluation)
        db.commit()
    return evaluation
