from sqlalchemy import Column, Integer, String
from app.db.base import Base


class RevisitReason(Base):
    __tablename__ = "revisit_reasons"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    description = Column(String, nullable=True)
