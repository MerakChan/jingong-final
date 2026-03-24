from sqlalchemy import Column, DateTime, Integer, JSON, String
from sqlalchemy.sql import func

from backend.core.database import Base


class DashboardSnapshot(Base):
    __tablename__ = "dashboard_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(100), nullable=False, default="酱油")
    data_origin = Column(String(20), nullable=False, default="live")
    raw_detail = Column(JSON, nullable=False)
    dashboard_data = Column(JSON, nullable=False)
    processing_data = Column(JSON, nullable=False)
    meta_data = Column(JSON, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
