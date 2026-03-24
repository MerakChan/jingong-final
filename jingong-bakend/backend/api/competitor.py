from fastapi import APIRouter, Query

from backend.services import competitor_service
from backend.utils.response import success

router = APIRouter(prefix="/api/competitor", tags=["competitor"])


@router.get("/list")
async def get_competitor_data(
    platform: str = Query(default="all"),
    keyword: str = Query(default=""),
) -> dict:
    data = await competitor_service.get_competitor_data(platform=platform, keyword=keyword)
    return success(data=data)


@router.get("/news")
async def get_market_news() -> dict:
    data = await competitor_service.get_market_news()
    return success(data=data)
