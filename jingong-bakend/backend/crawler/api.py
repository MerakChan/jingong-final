import logging
from typing import List

from fastapi import APIRouter, HTTPException, Query

from backend.crawler.schemas import CrawlerFetchRequest
from backend.crawler.service import fetch_all_data

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/crawler", tags=["crawler-module"])


@router.get("/fetch")
async def fetch_crawler_data(
    keyword: str = Query(..., min_length=1, description="主关键词，例如：酱油"),
    brand_keywords: str = Query("", description="竞品品牌关键词，逗号分隔，如 海天,千禾"),
    hot_words: str = Query("", description="行业热词，逗号分隔，如 零添加,有机酱油"),
    task_interval_minutes: int = Query(30, ge=5, le=1440, description="模拟定时任务周期（分钟）"),
) -> dict:
    try:
        return await fetch_all_data(
            keyword=keyword,
            brand_keywords=_parse_csv_keywords(brand_keywords),
            hot_words=_parse_csv_keywords(hot_words),
            task_interval_minutes=task_interval_minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Crawler fetch api failed. keyword=%s err=%s", keyword, exc)
        raise HTTPException(status_code=500, detail="crawler fetch failed") from exc


@router.post("/fetch")
async def fetch_crawler_data_post(payload: CrawlerFetchRequest) -> dict:
    try:
        return await fetch_all_data(
            keyword=payload.keyword,
            brand_keywords=payload.brand_keywords,
            hot_words=payload.hot_words,
            task_interval_minutes=payload.task_interval_minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Crawler fetch api(post) failed. payload=%s err=%s", payload.model_dump(), exc)
        raise HTTPException(status_code=500, detail="crawler fetch failed") from exc


def _parse_csv_keywords(raw: str) -> List[str]:
    if not raw.strip():
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]
