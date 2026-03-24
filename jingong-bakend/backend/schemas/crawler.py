from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, model_validator


DEFAULT_KEYWORD = "??"
DEFAULT_COMPETITOR_KEYWORDS = ["??", "??"]
DEFAULT_SENTIMENT_KEYWORDS = ["???", "????"]
DEFAULT_SELECTED_SOURCES = ["xiaohongshu", "jingdong", "baidu", "douyin"]


class CrawlerFrequency(str, Enum):
    MIN_30 = "30min"
    HOUR_1 = "1h"


class CrawlerConfigBase(BaseModel):
    platform: str = "xiaohongshu"
    selectedSources: List[str] = Field(default_factory=lambda: list(DEFAULT_SELECTED_SOURCES))
    keyword: str = Field(default=DEFAULT_KEYWORD, description="??????")
    competitorKeywords: List[str] = Field(default_factory=lambda: list(DEFAULT_COMPETITOR_KEYWORDS))
    sentimentKeywords: List[str] = Field(default_factory=lambda: list(DEFAULT_SENTIMENT_KEYWORDS))
    frequency: CrawlerFrequency = CrawlerFrequency.MIN_30

    @model_validator(mode="before")
    @classmethod
    def normalize_payload(cls, values):
        data = dict(values or {})
        platform = str(data.get("platform") or "xiaohongshu").strip().lower() or "xiaohongshu"
        raw_sources = data.get("selectedSources")
        if isinstance(raw_sources, str):
            raw_sources = [item.strip() for item in raw_sources.split(",") if item.strip()]
        selected = []
        seen = set()
        for item in raw_sources or [platform]:
            key = str(item or "").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            selected.append(key)
        if not selected:
            selected = [platform]
        data["selectedSources"] = selected
        data["platform"] = platform if platform in selected else selected[0]
        keyword = str(data.get("keyword") or "").strip()
        data["keyword"] = keyword or DEFAULT_KEYWORD
        return data


class CrawlerConfigSaveRequest(CrawlerConfigBase):
    pass


class CrawlerConfig(CrawlerConfigBase):
    lastRunTime: Optional[datetime] = None
    totalCount: int = 0


class CrawlerStatus(BaseModel):
    keyword: str = DEFAULT_KEYWORD
    lastRunTime: Optional[str] = None
    totalCount: int = 0
    freshness: str = "?"


class CrawlerRequest(BaseModel):
    pass
