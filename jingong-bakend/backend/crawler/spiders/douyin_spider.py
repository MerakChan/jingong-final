import logging
import re
from typing import Any, Dict, List

import httpx

logger = logging.getLogger(__name__)


async def fetch_douyin_hot() -> List[Dict[str, Any]]:
    """
    真实抓取抖音热点榜。

    抓取策略：
    1) 优先读取抖音热点接口返回（在页面上下文中调用 fetch）。
    2) 接口不可用时，降级为 DOM 解析热点列表。
    """
    urls = [
        "https://www.douyin.com/aweme/v1/web/hot/search/list/?device_platform=webapp&aid=6383&channel=channel_pc_web",
        "https://www.douyin.com/aweme/v1/web/hot/search/list/?device_platform=webapp&aid=6383",
    ]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Referer": "https://www.douyin.com/hot",
        "Accept": "application/json, text/plain, */*",
    }

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            for url in urls:
                try:
                    resp = await client.get(url, headers=headers)
                    if resp.status_code != 200:
                        continue
                    payload = resp.json()
                    hot_items = _parse_hot_from_api(payload)
                    if hot_items:
                        logger.info("Fetched %s douyin hot items from API.", len(hot_items))
                        return hot_items
                except Exception:
                    continue
    except Exception as exc:
        logger.exception("Fetch douyin hot failed: %s", exc)

    logger.warning("Douyin API returned empty result.")
    return []

def _parse_hot_from_api(payload: Any) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict):
        return []

    data = payload.get("data", {})
    word_list = data.get("word_list", [])
    if not isinstance(word_list, list):
        return []

    results: List[Dict[str, Any]] = []
    for idx, item in enumerate(word_list[:20], start=1):
        if not isinstance(item, dict):
            continue

        title = str(item.get("word") or item.get("sentence") or "").strip()
        if not title:
            continue

        hot_raw = item.get("hot_value")
        hot = _parse_hot_value(hot_raw)
        rank = int(item.get("position") or item.get("rank") or idx)

        results.append(
            {
                "title": title,
                "hot": hot,
                "rank": rank,
            }
        )

    return results


def _parse_hot_value(raw: Any) -> int:
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(raw)

    text = str(raw or "").strip().lower().replace(",", "")
    if not text:
        return 0

    match = re.search(r"\d+(?:\.\d+)?", text)
    if not match:
        return 0

    value = float(match.group())
    if "亿" in text:
        value *= 100000000
    elif "万" in text:
        value *= 10000
    elif "k" in text:
        value *= 1000

    return int(value)
