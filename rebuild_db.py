import sys
import os

sys.path.append(r"D:\chenxuan\jingong\jingong\jingong-bakend")

from backend.core.database import engine, Base
from backend.models.crawler import CrawlTask, RawData, CleanedData, TagData, CompetitorData, DataLineage

print("Dropping all tables...")
Base.metadata.drop_all(bind=engine)
print("Creating all tables...")
Base.metadata.create_all(bind=engine)
print("Done!")
