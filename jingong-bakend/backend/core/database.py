from typing import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from backend.core.config import settings

connect_args = {"check_same_thread": False} if settings.mysql_url.startswith("sqlite") else {}
engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    pool_recycle=3600 if not settings.mysql_url.startswith("sqlite") else -1,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
    _sync_schema()


def _sync_schema() -> None:
    inspector = inspect(engine)
    column_map = {
        "raw_data": {
            "data_origin": "ALTER TABLE raw_data ADD COLUMN data_origin VARCHAR(20) NOT NULL DEFAULT 'live'",
        },
        "competitor_data": {
            "keyword": "ALTER TABLE competitor_data ADD COLUMN keyword VARCHAR(100) NULL",
            "data_origin": "ALTER TABLE competitor_data ADD COLUMN data_origin VARCHAR(20) NOT NULL DEFAULT 'live'",
        },
        "crawler_config": {
            "keyword": "ALTER TABLE crawler_config ADD COLUMN keyword VARCHAR(100) NOT NULL DEFAULT '酱油'",
        },
        "data_lineage": {
            "keyword": "ALTER TABLE data_lineage ADD COLUMN keyword VARCHAR(100) NOT NULL DEFAULT '酱油'",
        },
        "dashboard_snapshots": {
            "keyword": "ALTER TABLE dashboard_snapshots ADD COLUMN keyword VARCHAR(100) NOT NULL DEFAULT '酱油'",
            "data_origin": "ALTER TABLE dashboard_snapshots ADD COLUMN data_origin VARCHAR(20) NOT NULL DEFAULT 'live'",
            "raw_detail": "ALTER TABLE dashboard_snapshots ADD COLUMN raw_detail JSON NULL",
            "dashboard_data": "ALTER TABLE dashboard_snapshots ADD COLUMN dashboard_data JSON NULL",
            "processing_data": "ALTER TABLE dashboard_snapshots ADD COLUMN processing_data JSON NULL",
            "meta_data": "ALTER TABLE dashboard_snapshots ADD COLUMN meta_data JSON NULL",
        },
    }

    with engine.begin() as conn:
        for table_name, columns in column_map.items():
            if not inspector.has_table(table_name):
                continue
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, ddl in columns.items():
                if column_name not in existing:
                    conn.execute(text(ddl))

        if inspector.has_table("dashboard_snapshots"):
            existing = {column["name"] for column in inspector.get_columns("dashboard_snapshots")}
            if {"raw_detail", "dashboard_data", "processing_data", "meta_data"}.issubset(existing):
                conn.execute(text("UPDATE dashboard_snapshots SET raw_detail = JSON_OBJECT() WHERE raw_detail IS NULL"))
