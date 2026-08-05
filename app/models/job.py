from sqlalchemy import Boolean, Column, DateTime, Date, Integer, String
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.db.base import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_number = Column(String, unique=True, nullable=False, index=True)
    client_name = Column(String, nullable=True)
    work_date = Column(Date, nullable=False)
    job_type = Column(String, nullable=True)
    is_profitable = Column(Boolean, nullable=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    evaluations = relationship("JobEvaluation", back_populates="job")
