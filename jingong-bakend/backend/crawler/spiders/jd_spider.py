import logging
import re
from typing import Any, Dict, List
from urllib.parse import quote

import httpx

from backend.crawler.scheduler import now_utc, to_iso

logger = logging.getLogger(__name__)


async def fetch_jd_keyword_items(keyword: str) -> List[Dict[str, Any]]:
    query = str(keyword or "").strip()
    if not query:
        return []

    url = f"https://search.jd.com/Search?keyword={quote(query)}&enc=utf-8"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Referer": "https://www.jd.com/",
    }

    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True, headers=headers, trust_env=False) as client:
            response = await client.get(url)
        if response.status_code != 200:
            logger.warning("JD keyword search failed. keyword=%s status=%s", query, response.status_code)
            return []

        items = _parse_jd_search_html(response.text, query, url)
        logger.info("Fetched %s jd keyword items. keyword=%s", len(items), query)
        return items
    except Exception as exc:
        logger.exception("Fetch jd keyword items failed. keyword=%s error=%s", query, exc)
        return []


def _parse_jd_search_html(html: str, keyword: str, source_url: str) -> List[Dict[str, Any]]:
    if not html:
        return []

    items = _parse_by_blocks(html, keyword, source_url)
    if items:
        return items

    items = _parse_by_column_lists(html, keyword, source_url)
    if items:
        return items

    return _parse_by_embedded_fields(html, keyword, source_url)


def _parse_by_blocks(html: str, keyword: str, source_url: str) -> List[Dict[str, Any]]:
    block_pattern = re.compile(r'<li[^>]+class="gl-item"[^>]*?(?:data-sku|data-spu)="(?P<sku>\d+)"[^>]*>(?P<body>.*?)</li>', re.S)
    items: List[Dict[str, Any]] = []

    for match in block_pattern.finditer(html):
        body = match.group("body")
        item = _build_item_from_body(body, keyword, source_url)
        if not item:
            continue
        items.append(item)
        if len(items) >= 12:
            break
    return items


def _parse_by_column_lists(html: str, keyword: str, source_url: str) -> List[Dict[str, Any]]:
    titles = [_clean_text(item) for item in re.findall(r'<div class="p-name[^"]*"[^>]*>.*?<em[^>]*>(.*?)</em>', html, re.S)]
    prices = [_parse_price(item) for item in re.findall(r'<div class="p-price[^"]*"[^>]*>.*?<i[^>]*>(.*?)</i>', html, re.S)]
    reviews = [_parse_count(item) for item in re.findall(r'<div class="p-commit[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>', html, re.S)]
    shops = [_clean_text(item) for item in re.findall(r'<div class="p-shop[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>', html, re.S)]

    items: List[Dict[str, Any]] = []
    for index, title in enumerate(titles[:12]):
        if not title:
            continue
        price = prices[index] if index < len(prices) else 0.0
        review_count = reviews[index] if index < len(reviews) else 0
        shop = shops[index] if index < len(shops) else ""
        items.append(_build_item(keyword, source_url, title, price, review_count, shop))
    return items


def _parse_by_embedded_fields(html: str, keyword: str, source_url: str) -> List[Dict[str, Any]]:
    names = [_clean_text(item) for item in re.findall(r'"wname"\s*:\s*"(.*?)"', html)]
    prices = [_parse_price(item) for item in re.findall(r'"jdPrice"\s*:\s*"(.*?)"', html)]
    reviews = [_parse_count(item) for item in re.findall(r'"good"\s*:\s*"(.*?)"', html)]

    items: List[Dict[str, Any]] = []
    for index, title in enumerate(names[:12]):
        if not title:
            continue
        price = prices[index] if index < len(prices) else 0.0
        review_count = reviews[index] if index < len(reviews) else 0
        items.append(_build_item(keyword, source_url, title, price, review_count, "\u4eac\u4e1c"))
    return items


def _build_item_from_body(body: str, keyword: str, source_url: str) -> Dict[str, Any] | None:
    title = _clean_text(_search_first(body, r'<div class="p-name[^"]*"[^>]*>.*?<em[^>]*>(.*?)</em>'))
    if not title:
        title = _clean_text(_search_first(body, r'<a[^>]+title="(.*?)"'))
    if not title:
        return None
    price = _parse_price(_search_first(body, r'<div class="p-price[^"]*"[^>]*>.*?<i[^>]*>(.*?)</i>'))
    review_count = _parse_count(_search_first(body, r'<div class="p-commit[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>'))
    shop = _clean_text(_search_first(body, r'<div class="p-shop[^"]*"[^>]*>.*?<a[^>]*>(.*?)</a>'))
    return _build_item(keyword, source_url, title, price, review_count, shop)


def _build_item(keyword: str, source_url: str, title: str, price: float, review_count: int, shop: str) -> Dict[str, Any]:
    return {
        "platform": "jingdong",
        "keyword": keyword,
        "title": title,
        "content": f"{title} {shop}".strip(),
        "price": price,
        "user_review_count": review_count,
        "shop_name": shop,
        "promotion": price > 0 and price <= 39.9,
        "source_url": source_url,
        "captured_at": to_iso(now_utc()),
        "data_origin": "live",
    }


def _search_first(text: str, pattern: str) -> str:
    match = re.search(pattern, text, re.S)
    return match.group(1) if match else ""


def _parse_price(raw: Any) -> float:
    text = str(raw or "").replace(",", "")
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if not match:
        return 0.0
    return round(float(match.group(1)), 2)


def _parse_count(raw: Any) -> int:
    text = _clean_text(str(raw or "")).lower().replace(",", "")
    if not text:
        return 0
    if "\u4e07" in text:
        match = re.search(r"(\d+(?:\.\d+)?)", text)
        if match:
            return int(float(match.group(1)) * 10000)
    match = re.search(r"(\d+)", text)
    if match:
        return int(match.group(1))
    return 0


def _clean_text(value: Any) -> str:
    text = re.sub(r"<[^>]+>", "", str(value or ""))
    text = text.replace("&nbsp;", " ").replace("&#43;", "+")
    return re.sub(r"\s+", " ", text).strip()
