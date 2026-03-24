import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List

from backend.core.redis import cache_delete
from backend.crawler import service as crawler_module_service
from backend.crawler.scheduler import get_scheduler_state, start_scheduler, stop_scheduler
from backend.schemas.crawler import (
    CrawlerConfig,
    CrawlerConfigSaveRequest,
    DEFAULT_COMPETITOR_KEYWORDS,
    DEFAULT_KEYWORD,
    DEFAULT_SELECTED_SOURCES,
    DEFAULT_SENTIMENT_KEYWORDS,
)
from backend.services import storage_service

logger = logging.getLogger(__name__)

SOURCE_OPTIONS = [
    {"key": "xiaohongshu", "label": "小红书", "en": "Xiaohongshu", "enabled": True},
    {"key": "jingdong", "label": "京东搜索", "en": "JD Search", "enabled": True},
    {"key": "baidu", "label": "百度搜索", "en": "Baidu Search", "enabled": True},
    {"key": "douyin", "label": "抖音热榜", "en": "Douyin Hot", "enabled": True},
]
MAX_HISTORY_SIZE = 24
run_lock = asyncio.Lock()

crawler_config = CrawlerConfig(
    platform="xiaohongshu",
    selectedSources=list(DEFAULT_SELECTED_SOURCES),
    keyword=DEFAULT_KEYWORD,
    competitorKeywords=list(DEFAULT_COMPETITOR_KEYWORDS),
    sentimentKeywords=list(DEFAULT_SENTIMENT_KEYWORDS),
)
detail_cache: Dict[str, Any] = {}
detail_history: List[Dict[str, Any]] = []


def _ensure_config_loaded() -> None:
    global crawler_config
    persisted = storage_service.load_latest_crawler_config()
    if not persisted:
        return
    crawler_config.selectedSources = _normalize_selected_sources(
        persisted.get("selectedSources") or persisted.get("platform"),
        DEFAULT_SELECTED_SOURCES,
    )
    crawler_config.platform = persisted.get("platform") or crawler_config.selectedSources[0]
    if crawler_config.platform not in crawler_config.selectedSources:
        crawler_config.platform = crawler_config.selectedSources[0]
    crawler_config.keyword = persisted.get("keyword") or crawler_config.keyword
    crawler_config.competitorKeywords = _normalize_keywords(
        persisted.get("competitorKeywords") or [],
        DEFAULT_COMPETITOR_KEYWORDS,
    )
    crawler_config.sentimentKeywords = _normalize_keywords(
        persisted.get("sentimentKeywords") or [],
        DEFAULT_SENTIMENT_KEYWORDS,
    )
    crawler_config.frequency = persisted.get("frequency") or crawler_config.frequency
    crawler_config.lastRunTime = persisted.get("lastRunTime")
    crawler_config.totalCount = int(persisted.get("totalCount") or 0)


def get_current_keyword() -> str:
    return crawler_config.keyword


def _snapshot_cache_key(keyword: str) -> str:
    safe_keyword = str(keyword or DEFAULT_KEYWORD).strip().lower().replace(" ", "_")
    return f"business_snapshot:{safe_keyword}"


def _frequency_value(value: Any) -> str:
    return str(getattr(value, "value", value))


async def _invalidate_snapshot_cache(*keywords: str) -> None:
    keys = {_snapshot_cache_key(keyword) for keyword in keywords if str(keyword or "").strip()}
    if keys:
        await cache_delete(*keys)


def _format_time(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.strftime("%Y-%m-%d %H:%M")


def _normalize_keywords(items: List[str], fallback: List[str] | None = None) -> List[str]:
    cleaned: List[str] = []
    seen = set()
    for raw in items or []:
        keyword = str(raw or "").strip()
        if not keyword or keyword in seen:
            continue
        seen.add(keyword)
        cleaned.append(keyword)
    return cleaned or list(fallback or [])


def _normalize_selected_sources(raw: Any, fallback: List[str] | None = None) -> List[str]:
    if isinstance(raw, str):
        items = [item.strip() for item in raw.split(",") if item.strip()]
    elif isinstance(raw, list):
        items = raw
    else:
        items = []
    cleaned: List[str] = []
    seen = set()
    enabled = {item["key"] for item in SOURCE_OPTIONS if item.get("enabled")}
    for item in items:
        key = str(item or "").strip().lower()
        if not key or key in seen or key not in enabled:
            continue
        seen.add(key)
        cleaned.append(key)
    if cleaned:
        return cleaned
    return list(fallback or DEFAULT_SELECTED_SOURCES)


def get_freshness(last_run_time: datetime | None) -> str:
    if last_run_time is None:
        return "?"

    delta_seconds = (datetime.now() - last_run_time).total_seconds()
    if delta_seconds <= 5 * 60:
        return "?"
    if delta_seconds <= 30 * 60:
        return "?"
    return "?"


async def get_config() -> Dict[str, Any]:
    _ensure_config_loaded()
    return {
        "platform": crawler_config.platform,
        "selectedSources": list(crawler_config.selectedSources),
        "keyword": crawler_config.keyword,
        "competitorKeywords": list(crawler_config.competitorKeywords),
        "sentimentKeywords": list(crawler_config.sentimentKeywords),
        "frequency": _frequency_value(crawler_config.frequency),
        "lastRunTime": _format_time(crawler_config.lastRunTime),
        "totalCount": crawler_config.totalCount,
    }


async def get_source_options() -> Dict[str, Any]:
    _ensure_config_loaded()
    return {
        "current": crawler_config.platform,
        "selectedSources": list(crawler_config.selectedSources),
        "options": [dict(item) for item in SOURCE_OPTIONS],
    }


async def save_config(payload: CrawlerConfigSaveRequest) -> Dict[str, Any]:
    global crawler_config, detail_cache, detail_history
    _ensure_config_loaded()

    previous_keyword = crawler_config.keyword
    enabled_platforms = {item["key"] for item in SOURCE_OPTIONS if item.get("enabled")}
    selected_sources = [item for item in _normalize_selected_sources(payload.selectedSources, [payload.platform]) if item in enabled_platforms]
    if not selected_sources:
        raise ValueError(f"platform currently only supports {', '.join(sorted(enabled_platforms))}")

    crawler_config.selectedSources = selected_sources
    crawler_config.platform = payload.platform if payload.platform in selected_sources else selected_sources[0]
    crawler_config.keyword = str(payload.keyword or DEFAULT_KEYWORD).strip() or DEFAULT_KEYWORD
    crawler_config.competitorKeywords = _normalize_keywords(payload.competitorKeywords, DEFAULT_COMPETITOR_KEYWORDS)
    crawler_config.sentimentKeywords = _normalize_keywords(payload.sentimentKeywords, DEFAULT_SENTIMENT_KEYWORDS)
    crawler_config.frequency = payload.frequency
    crawler_config.lastRunTime = None
    crawler_config.totalCount = 0
    detail_cache = {}
    detail_history = []

    await _invalidate_snapshot_cache(previous_keyword, crawler_config.keyword)
    storage_service.save_crawler_config_state(
        platform=",".join(crawler_config.selectedSources),
        selected_sources=list(crawler_config.selectedSources),
        keyword=crawler_config.keyword,
        competitor_keywords=list(crawler_config.competitorKeywords),
        sentiment_keywords=list(crawler_config.sentimentKeywords),
        frequency=_frequency_value(crawler_config.frequency),
        last_run_time=crawler_config.lastRunTime,
        total_count=crawler_config.totalCount,
    )
    await start_scheduler(crawler_config, run_scheduler_cycle)

    logger.info(
        "Crawler config saved. platform=%s selectedSources=%s keyword=%s frequency=%s competitorKeywords=%s sentimentKeywords=%s",
        crawler_config.platform,
        crawler_config.selectedSources,
        crawler_config.keyword,
        crawler_config.frequency,
        crawler_config.competitorKeywords,
        crawler_config.sentimentKeywords,
    )

    return await get_config()


async def run_scheduler_cycle() -> int:
    return await run_once(source="scheduler")


async def run_once(source: str = "manual") -> int:
    global crawler_config
    _ensure_config_loaded()
    if run_lock.locked():
        logger.info("Crawler run skipped because another task is running. source=%s", source)
        return 0

    async with run_lock:
        detail = await get_detail(force_refresh=True)
        increment = _count_detail_records(detail)

        crawler_config.lastRunTime = datetime.now()
        crawler_config.totalCount += increment
        await _invalidate_snapshot_cache(crawler_config.keyword)
        storage_service.save_crawler_config_state(
            platform=",".join(crawler_config.selectedSources),
            selected_sources=list(crawler_config.selectedSources),
            keyword=crawler_config.keyword,
            competitor_keywords=list(crawler_config.competitorKeywords),
            sentiment_keywords=list(crawler_config.sentimentKeywords),
            frequency=_frequency_value(crawler_config.frequency),
            last_run_time=crawler_config.lastRunTime,
            total_count=crawler_config.totalCount,
        )
        from backend.services import business_data_service

        await business_data_service.get_business_snapshot(force_refresh=True)

        logger.info(
            "Crawler run finished. source=%s keyword=%s selectedSources=%s increment=%s totalCount=%s",
            source,
            crawler_config.keyword,
            crawler_config.selectedSources,
            increment,
            crawler_config.totalCount,
        )
        return increment


async def stop_scheduler_task() -> Dict[str, Any]:
    await stop_scheduler()
    return await get_status()


async def get_status() -> Dict[str, Any]:
    _ensure_config_loaded()
    scheduler_state = get_scheduler_state()
    next_run_time = None
    if crawler_config.lastRunTime and scheduler_state.get("running") and scheduler_state.get("simulatedIntervalSeconds"):
        next_run_time = crawler_config.lastRunTime + timedelta(seconds=int(scheduler_state["simulatedIntervalSeconds"]))

    detail = dict(detail_cache) if detail_cache else {}
    if not detail:
        persisted = storage_service.get_latest_snapshot(crawler_config.keyword, prefer_live=True)
        if persisted:
            detail = dict(persisted.get("raw_detail") or {})
    source_stats = {
        "douyinHotCount": len(detail.get("douyin_hot", [])),
        "xiaohongshuNoteCount": len(detail.get("xiaohongshu_notes", [])),
        "jingdongItemCount": len(detail.get("jingdong_search", [])),
        "baiduResultCount": len(detail.get("baidu_results", [])),
        "competitorBrandCount": len(detail.get("competitor_monitoring", [])),
        "socialHotWordCount": len(detail.get("social_discussion", [])),
    }

    return {
        "keyword": crawler_config.keyword,
        "platform": crawler_config.platform,
        "selectedSources": list(crawler_config.selectedSources),
        "lastRunTime": _format_time(crawler_config.lastRunTime),
        "totalCount": crawler_config.totalCount,
        "freshness": get_freshness(crawler_config.lastRunTime),
        "taskRunning": run_lock.locked(),
        "schedulerRunning": bool(scheduler_state.get("running")),
        "simulatedIntervalSeconds": int(scheduler_state.get("simulatedIntervalSeconds") or 0),
        "nextRunTime": _format_time(next_run_time),
        "lastUpdatedAt": detail.get("last_updated_at"),
        "freshnessLabel": detail.get("freshness_label"),
        "dataOrigin": detail.get("data_origin", "live"),
        "sourceStats": source_stats,
    }


async def get_detail(force_refresh: bool = False) -> Dict[str, Any]:
    global detail_cache
    _ensure_config_loaded()

    if detail_cache and not force_refresh:
        return dict(detail_cache)
    if not force_refresh:
        persisted = storage_service.get_latest_snapshot(crawler_config.keyword, prefer_live=True)
        if persisted and persisted.get("raw_detail"):
            detail_cache = _normalize_detail_payload(dict(persisted["raw_detail"]), 60 if crawler_config.frequency == "1h" else 30)
            return dict(detail_cache)

    interval_minutes = 60 if crawler_config.frequency == "1h" else 30
    payload: Dict[str, Any] = await crawler_module_service.fetch_all_data(
        keyword=crawler_config.keyword,
        selected_sources=list(crawler_config.selectedSources),
        brand_keywords=crawler_config.competitorKeywords,
        hot_words=crawler_config.sentimentKeywords,
        task_interval_minutes=interval_minutes,
        force_refresh=force_refresh,
    )

    detail_cache = _normalize_detail_payload(payload, interval_minutes)
    _record_history(detail_cache)
    await _invalidate_snapshot_cache(crawler_config.keyword)
    return dict(detail_cache)


async def get_detail_history() -> List[Dict[str, Any]]:
    _ensure_config_loaded()
    if detail_history:
        return [dict(item) for item in detail_history]
    persisted = storage_service.get_recent_snapshot_details(crawler_config.keyword, limit=MAX_HISTORY_SIZE)
    if persisted:
        return persisted
    return []


async def get_detail_summary() -> Dict[str, Any]:
    detail = await get_detail(force_refresh=False)
    scheduler_state = get_scheduler_state()
    next_run_time = None
    if scheduler_state.get("running") and detail.get("schedule", {}).get("next_run_at"):
        next_run_time = detail.get("schedule", {}).get("next_run_at")
    return {
        "platform": crawler_config.platform,
        "selectedSources": list(crawler_config.selectedSources),
        "keyword": crawler_config.keyword,
        "lastUpdatedAt": detail.get("last_updated_at"),
        "freshnessLabel": detail.get("freshness_label"),
        "dataOrigin": detail.get("data_origin", "live"),
        "schedulerRunning": bool(scheduler_state.get("running")),
        "simulatedIntervalSeconds": int(scheduler_state.get("simulatedIntervalSeconds") or 0),
        "nextRunTime": next_run_time,
        "sourceStats": {
            "douyinHotCount": len(detail.get("douyin_hot", [])),
            "xiaohongshuNoteCount": len(detail.get("xiaohongshu_notes", [])),
            "jingdongItemCount": len(detail.get("jingdong_search", [])),
            "baiduResultCount": len(detail.get("baidu_results", [])),
            "competitorBrandCount": len(detail.get("competitor_monitoring", [])),
            "socialHotWordCount": len(detail.get("social_discussion", [])),
        },
    }


def _normalize_detail_payload(payload: Dict[str, Any], interval_minutes: int) -> Dict[str, Any]:
    data = dict(payload or {})
    data["config"] = data.get("config") or {
        "platform": crawler_config.platform,
        "selected_sources": list(crawler_config.selectedSources),
        "keyword": crawler_config.keyword,
        "brand_keywords": list(crawler_config.competitorKeywords),
        "hot_words": list(crawler_config.sentimentKeywords),
        "task_interval_minutes": interval_minutes,
    }
    data["douyin_hot"] = data.get("douyin_hot") or []
    data["xiaohongshu_notes"] = data.get("xiaohongshu_notes") or []
    data["jingdong_search"] = data.get("jingdong_search") or []
    data["baidu_results"] = data.get("baidu_results") or []
    data["competitor_monitoring"] = data.get("competitor_monitoring") or []
    data["social_discussion"] = data.get("social_discussion") or []
    data["last_updated_at"] = data.get("last_updated_at")
    data["freshness_label"] = data.get("freshness_label") or "????"
    data["schedule"] = data.get("schedule") or {
        "simulated": True,
        "enabled": True,
        "interval_minutes": interval_minutes,
        "last_run_at": data.get("last_updated_at"),
        "next_run_at": data.get("last_updated_at"),
    }
    return data


def _record_history(detail: Dict[str, Any]) -> None:
    snapshot_time = str(detail.get("last_updated_at") or "").strip()
    if not snapshot_time:
        return

    if detail_history and str(detail_history[-1].get("last_updated_at") or "") == snapshot_time:
        detail_history[-1] = dict(detail)
        return

    detail_history.append(dict(detail))
    if len(detail_history) > MAX_HISTORY_SIZE:
        del detail_history[:-MAX_HISTORY_SIZE]


def _count_detail_records(detail: Dict[str, Any]) -> int:
    total = len(detail.get("douyin_hot", []))
    total += len(detail.get("xiaohongshu_notes", []))
    total += len(detail.get("jingdong_search", []))
    total += len(detail.get("baidu_results", []))
    total += sum(len(item.get("products", [])) for item in detail.get("competitor_monitoring", []))
    total += len(detail.get("social_discussion", []))
    return total
