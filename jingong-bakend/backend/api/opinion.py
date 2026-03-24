from fastapi import APIRouter, Query

from backend.services import opinion_service
from backend.utils.response import success

router = APIRouter(prefix="/api/opinion", tags=["opinion"])


@router.get("/analyze")
async def analyze_opinion(keyword: str = Query(default="")) -> dict:
    data = await opinion_service.analyze_opinion(keyword=keyword)
    return success(data=data)
