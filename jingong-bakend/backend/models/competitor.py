from sqlalchemy import Column, Integer

from backend.core.database import Base


class CompetitorData(Base):
    __tablename__ = "competitor_data"

    id = Column(Integer, primary_key=True, index=True)
