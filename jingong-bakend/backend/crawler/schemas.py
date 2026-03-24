from typing import List

from pydantic import BaseModel, Field


class CrawlerFetchRequest(BaseModel):
    keyword: str = Field(..., min_length=1, description="主搜索关键词")
    brand_keywords: List[str] = Field(
        default_factory=list,
        description="竞品品牌关键词，用户上传，默认空",
    )
    hot_words: List[str] = Field(
        default_factory=list,
        description="行业热词列表，默认空",
    )
    task_interval_minutes: int = Field(
        default=30,
        ge=5,
        le=1440,
        description="模拟定时任务周期（分钟）",
    )
