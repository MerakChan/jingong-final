from fastapi import APIRouter

from backend.services import dashboard_service
from backend.utils.response import success

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview")
async def get_dashboard_overview() -> dict:
    data = await dashboard_service.get_dashboard_overview()
    return success(data=data)


@router.get("/processing")
async def get_processing_overview() -> dict:
    data = await dashboard_service.get_processing_overview()
    return success(data=data)


@router.get("/trend")
async def get_trend_data() -> dict:
    data = await dashboard_service.get_trend_data()
    return success(data=data)
