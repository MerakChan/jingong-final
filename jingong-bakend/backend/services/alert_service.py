from typing import Any, Dict, List

from backend.services import business_data_service


async def get_current_alerts() -> List[Dict[str, Any]]:
    snapshot = await business_data_service.get_business_snapshot()
    return snapshot["report"]["alerts"]


async def get_alert_history(limit: int = 20) -> List[Dict[str, Any]]:
    snapshot = await business_data_service.get_business_snapshot()
    items = snapshot["competitor"]["news"]
    return items[: max(limit, 0)]
