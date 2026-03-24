import logging
import re
from typing import Any, Dict, List
from urllib.parse import quote

import httpx

from backend.crawler.scheduler import now_utc, to_iso

logger = logging.getLogger(__name__)


async def fetch_baidu_results(keyword: str) -> List[Dict[str, Any]]:
    query = str(keyword or "").strip()
    if not query:
        return []

    url = f"https://www.baidu.com/s?wd={quote(query)}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Referer": "https://www.baidu.com/",
    }

    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=headers, trust_env=False) as client:
            response = await client.get(url)
        if response.status_code != 200:
            logger.warning("Baidu search failed. keyword=%s status=%s", query, response.status_code)
            return []

        results = _parse_baidu_html(response.text, query, url)
        logger.info("Fetched %s baidu results. keyword=%s", len(results), query)
        return results
    except Exception as exc:
        logger.exception("Fetch baidu results failed. keyword=%s error=%s", query, exc)
        return []



def _parse_baidu_html(html: str, keyword: str, source_url: str) -> List[Dict[str, Any]]:
    if not html:
        return []

    block_pattern = re.compile(
        r'<div[^>]+class="[^"]*(?:result|result-op)[^"]*"[^>]*id="(?P<rid>\d+)"[^>]*>(?P<body>.*?)</div>\s*</div>',
        re.S,
    )
    results: List[Dict[str, Any]] = []

    for index, match in enumerate(block_pattern.finditer(html), start=1):
        body = match.group("body")
        title = _clean_text(_search_first(body, r"<h3[^>]*>.*?<a[^>]*>(.*?)</a>"))
        summary = _clean_text(
            _search_first(body, r'<div[^>]+class="[^"]*(?:c-abstract|content-right_8Zs40)[^"]*"[^>]*>(.*?)</div>')
            or _search_first(body, r'<span[^>]+class="content-right_8Zs40"[^>]*>(.*?)</span>')
            or _search_first(body, r'<div[^>]+class="[^"]*c-span-last[^"]*"[^>]*>(.*?)</div>')
        )
        if not title:
            continue

        results.append(
            {
                "platform": "baidu",
                "keyword": keyword,
                "title": title,
                "content": summary or title,
                "rank": index,
                "source_url": source_url,
                "captured_at": to_iso(now_utc()),
                "data_origin": "live",
            }
        )
        if len(results) >= 10:
            break

    return results



def _search_first(text: str, pattern: str) -> str:
    match = re.search(pattern, text, re.S)
    return match.group(1) if match else ""



def _clean_text(value: Any) -> str:
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    text = text.replace("&nbsp;", " ").replace("&quot;", '"').replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()
