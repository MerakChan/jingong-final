from typing import Any, Dict, List

from backend.services import business_data_service


async def get_competitor_data(platform: str = "all", keyword: str = "") -> List[Dict[str, Any]]:
    snapshot = await business_data_service.get_business_snapshot()
    items = snapshot["competitor"]["list"]
    filtered = items

    platform_value = (platform or "all").strip().lower()
    keyword_value = (keyword or "").strip().lower()

    if platform_value and platform_value != "all":
        filtered = [item for item in filtered if platform_value in item.get("platforms", [])]

    if keyword_value:
        filtered = [item for item in filtered if keyword_value in item.get("name", "").lower()]

    return filtered


async def get_market_news() -> List[Dict[str, Any]]:
    snapshot = await business_data_service.get_business_snapshot()
    return snapshot["competitor"]["news"]
