from sqlalchemy import Column, Integer

from backend.core.database import Base


class OpinionRecord(Base):
    __tablename__ = "opinion_records"

    id = Column(Integer, primary_key=True, index=True)
