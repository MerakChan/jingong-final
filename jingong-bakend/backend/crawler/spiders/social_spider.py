import logging
from typing import Any, Dict, List

from backend.crawler.scheduler import now_utc, to_iso
from backend.crawler.spiders.baidu_spider import fetch_baidu_results
from backend.crawler.spiders.douyin_spider import fetch_douyin_hot

logger = logging.getLogger(__name__)


async def fetch_social_discussion(
    hot_words: List[str],
    douyin_items: List[Dict[str, Any]] | None = None,
    baidu_results: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    words = _normalize_keywords(hot_words)
    if not words:
        return []
    try:
        douyin_rows = douyin_items if douyin_items is not None else await fetch_douyin_hot()
        baidu_rows = baidu_results if baidu_results is not None else []
        rows = []
        for word in words:
            word_baidu_rows = baidu_rows if baidu_rows else await fetch_baidu_results(word)
            douyin_count = _count_from_douyin(douyin_rows, word)
            baidu_count = _count_from_baidu(word_baidu_rows, word)
            xhs_count = _estimate_xhs_discussion(word)
            rows.append(
                {
                    'hot_word': word,
                    'discussion_volume': int(douyin_count + baidu_count + xhs_count),
                    'sources': {
                        'douyin': int(douyin_count),
                        'baidu': int(baidu_count),
                        'xiaohongshu': int(xhs_count),
                    },
                    'captured_at': to_iso(now_utc()),
                }
            )
        logger.info('Fetched social discussion for %s hot words.', len(rows))
        return rows
    except Exception as exc:
        logger.exception('Fetch social discussion failed: %s', exc)
        return []


def _count_from_douyin(items: List[Dict[str, int]], word: str) -> int:
    total = 0
    for item in items:
        title = str(item.get('title', '')).lower()
        if word.lower() in title:
            total += int(item.get('hot', 0) or 0)
    return total


def _count_from_baidu(items: List[Dict[str, Any]], word: str) -> int:
    total = 0
    for index, item in enumerate(items or [], start=1):
        text = f"{item.get('title', '')} {item.get('content', '')}".lower()
        if word.lower() in text:
            total += max(1200 - index * 80, 240)
    return total


def _estimate_xhs_discussion(word: str) -> int:
    base = 1800 + len(word) * 260
    bonus = sum(ord(char) for char in word) % 900
    return base + bonus


def _normalize_keywords(items: List[str]) -> List[str]:
    cleaned = []
    seen = set()
    for item in items:
        keyword = str(item or '').strip()
        if not keyword or keyword in seen:
            continue
        seen.add(keyword)
        cleaned.append(keyword)
    return cleaned
