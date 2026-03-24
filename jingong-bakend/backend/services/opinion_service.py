from typing import Any, Dict, List

from backend.services import business_data_service


async def analyze_opinion(keyword: str = "") -> Dict[str, Any]:
    snapshot = await business_data_service.get_business_snapshot()
    opinion = dict(snapshot["opinion"])

    keyword_value = (keyword or "").strip().lower()
    if not keyword_value:
        return opinion

    comments: List[Dict[str, Any]] = []
    for item in opinion["comments"]:
        content = str(item.get("content", "")).lower()
        user = str(item.get("user", "")).lower()
        if keyword_value in content or keyword_value in user:
            comments.append(item)

    opinion["comments"] = comments
    return opinion
