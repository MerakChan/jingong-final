from typing import Any, Dict

from backend.services import business_data_service


async def get_dashboard_overview() -> Dict[str, Any]:
    snapshot = await business_data_service.get_business_snapshot()
    dashboard = dict(snapshot["dashboard"])
    dashboard["lastUpdatedAt"] = snapshot["meta"]["lastUpdatedAt"]
    dashboard["freshnessLabel"] = snapshot["meta"]["freshnessLabel"]
    dashboard["dataOrigin"] = snapshot["meta"].get("dataOrigin", "live")
    return dashboard


async def get_processing_overview() -> Dict[str, Any]:
    snapshot = await business_data_service.get_business_snapshot()
    processing = dict(snapshot["processing"])
    processing["lastUpdatedAt"] = snapshot["meta"]["lastUpdatedAt"]
    processing["dataOrigin"] = snapshot["meta"].get("dataOrigin", "live")
    return processing


async def get_trend_data() -> Dict[str, Any]:
    snapshot = await business_data_service.get_business_snapshot()
    return snapshot["dashboard"]["trendData"]
