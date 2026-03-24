from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.sql import func

from backend.core.database import Base

class CrawlTask(Base):
    __tablename__ = "crawl_task"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(100), nullable=False)
    platform = Column(String(50), nullable=False)
    status = Column(String(20), default="pending")  # pending, running, success, failed
    last_run_time = Column(DateTime, nullable=True)

class RawData(Base):
    __tablename__ = "raw_data"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), nullable=False)
    title = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)
    publish_time = Column(DateTime, nullable=True)
    keyword = Column(String(100), nullable=True)
    data_origin = Column(String(20), nullable=False, default="live")
    created_at = Column(DateTime, server_default=func.now())

class CleanedData(Base):
    __tablename__ = "cleaned_data"

    id = Column(Integer, primary_key=True, index=True)
    raw_id = Column(Integer, ForeignKey("raw_data.id"))
    is_valid = Column(Boolean, default=True)
    invalid_reason = Column(String(100), nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class TagData(Base):
    __tablename__ = "tag_data"

    id = Column(Integer, primary_key=True, index=True)
    data_id = Column(Integer, ForeignKey("raw_data.id"))  # Can link to raw or cleaned
    sentiment = Column(String(20), nullable=True)  # positive, neutral, negative
    category = Column(String(50), nullable=True)   # evaluation, cooking, ads, complain
    hot_keywords = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class CompetitorData(Base):
    __tablename__ = "competitor_data"

    id = Column(Integer, primary_key=True, index=True)
    brand = Column(String(100), nullable=False)
    keyword = Column(String(100), nullable=True)
    price = Column(Float, default=0.0)
    promotion = Column(Boolean, default=False)
    data_origin = Column(String(20), nullable=False, default="live")
    platform = Column(String(50), nullable=False)
    time = Column(DateTime, server_default=func.now())

class DataLineage(Base):
    __tablename__ = "data_lineage"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(100), nullable=False, default="酱油")
    stage = Column(String(50), nullable=False)
    record_count = Column(Integer, default=0)
    quality_score = Column(Float, default=0.0)
    updated_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="ready")


class CrawlerConfigRecord(Base):
    __tablename__ = "crawler_config"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), nullable=False, default="xiaohongshu")
    keyword = Column(String(100), nullable=False, default="酱油")
    competitor_keywords = Column(JSON, nullable=False, default=list)
    sentiment_keywords = Column(JSON, nullable=False, default=list)
    frequency = Column(String(20), nullable=False, default="30min")
    last_run_time = Column(DateTime, nullable=True)
    total_count = Column(Integer, default=0)
