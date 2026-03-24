from fastapi import APIRouter, Query

from backend.services import alert_service
from backend.utils.response import success

router = APIRouter(prefix="/api/alert", tags=["alert"])


@router.get("/current")
async def get_current_alerts() -> dict:
    data = await alert_service.get_current_alerts()
    return success(data=data)


@router.get("/history")
async def get_alert_history(limit: int = Query(default=20, ge=1, le=100)) -> dict:
    data = await alert_service.get_alert_history(limit=limit)
    return success(data=data)
