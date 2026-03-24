from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.sql import func

from backend.core.database import Base

class AIReport(Base):
    __tablename__ = "ai_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_type = Column(String(20), nullable=False)
    summary_data = Column(JSON, nullable=True)
    html_content = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
