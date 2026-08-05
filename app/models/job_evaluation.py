from sqlalchemy import Boolean, Column, DateTime, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from datetime import date, datetime, timezone
from app.db.base import Base


class JobEvaluation(Base):
    __tablename__ = "job_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    crew_id = Column(Integer, ForeignKey("crew.id"), nullable=False)
    eval_date = Column(Date, nullable=False, default=date.today)
    revisit_reason_id = Column(Integer, ForeignKey("revisit_reasons.id"), nullable=True)

    # --- 10 evaluation criteria (True=pass, False=fail, None=not applicable) ---
    # 1. Was the worksheet filled out properly?
    worksheet_completed = Column(Boolean, nullable=True)
    # 2. Was a sketch created showing property corners and control points with numbers?
    sketch_created = Column(Boolean, nullable=True)
    # 3. Were adjacent corners located?
    adjacent_corners_located = Column(Boolean, nullable=True)
    # 4. Does the sketch show all improvements if needed?
    sketch_shows_improvements = Column(Boolean, nullable=True)
    # 5. Was the building(s) measured completely and did it close?
    building_measured_closed = Column(Boolean, nullable=True)
    # 6. Was a closed traverse run or a checkpoint used?
    traverse_or_checkpoint_used = Column(Boolean, nullable=True)
    # 7. Was the closing/check-in error noted on the sketch?
    closing_error_noted = Column(Boolean, nullable=True)
    # Linear closing/check-in error, in feet, as computed in CAD
    closing_error_value = Column(Float, nullable=True)
    # 8. Were boundary corners confirmed via distances?
    boundary_corners_confirmed = Column(Boolean, nullable=True)
    # 9. Was North observed?
    north_observed = Column(Boolean, nullable=True)
    # 10. Were sufficient pictures taken?
    sufficient_pictures = Column(Boolean, nullable=True)

    review_comments = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    job = relationship("Job", back_populates="evaluations")
    crew = relationship("Crew", back_populates="evaluations")
    revisit_reason = relationship("RevisitReason")

    @property
    def score(self) -> float:
        """Percentage score based on applicable (non-None) criteria."""
        criteria = [
            self.worksheet_completed,
            self.sketch_created,
            self.adjacent_corners_located,
            self.sketch_shows_improvements,
            self.building_measured_closed,
            self.traverse_or_checkpoint_used,
            self.closing_error_noted,
            self.boundary_corners_confirmed,
            self.north_observed,
            self.sufficient_pictures,
        ]
        applicable = [c for c in criteria if c is not None]
        if len(applicable) == 0:
            return 0.0
        return round(sum(1 for c in applicable if c) / len(applicable) * 100, 1)
