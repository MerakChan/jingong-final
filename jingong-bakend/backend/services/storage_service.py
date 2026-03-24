from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, Iterable, List

from backend.core.database import SessionLocal
from backend.models.crawler import (
    CleanedData,
    CompetitorData,
    CrawlerConfigRecord,
    DataLineage,
    RawData,
    TagData,
)
from backend.models.dashboard import DashboardSnapshot
from backend.utils.ai import analyze_sentiment_and_type

POSITIVE_HINTS = ("好", "推荐", "回购", "满意", "健康", "放心", "划算", "香")
NEGATIVE_HINTS = ("差", "踩雷", "失望", "投诉", "破损", "不好", "太咸", "太贵")
PROMOTION_HINTS = ("折扣", "满减", "促销", "优惠", "秒杀")
RECIPE_HINTS = ("做法", "菜谱", "凉拌", "红烧", "recipe")
REVIEW_HINTS = ("测评", "开箱", "体验", "评测", "实测")


def _fast_analyze_text(text: str) -> dict[str, str]:
    lowered = str(text or "").lower()
    
    pos_score = sum(1 for word in POSITIVE_HINTS if word in lowered)
    neg_score = sum(1 for word in NEGATIVE_HINTS if word in lowered)
    
    if pos_score > neg_score:
        sentiment = "positive"
    elif neg_score > pos_score:
        sentiment = "negative"
    else:
        sentiment = "neutral"
    
    if any(word in lowered for word in PROMOTION_HINTS):
        content_type = "促销"
    elif any(word in lowered for word in RECIPE_HINTS):
        content_type = "recipe"
    elif any(word in lowered for word in REVIEW_HINTS):
        content_type = "测评"
    else:
        content_type = "测评"
    
    return {"sentiment": sentiment, "content_type": content_type}


def load_latest_crawler_config() -> dict[str, Any] | None:
    db = SessionLocal()
    try:
        record = db.query(CrawlerConfigRecord).order_by(CrawlerConfigRecord.id.desc()).first()
        if record is None:
            return None
        selected_sources = [item.strip() for item in str(record.platform or '').split(',') if item.strip()]
        primary_platform = selected_sources[0] if selected_sources else str(record.platform or 'xiaohongshu')
        return {
            "platform": primary_platform,
            "selectedSources": selected_sources or [primary_platform],
            "keyword": record.keyword,
            "competitorKeywords": list(record.competitor_keywords or []),
            "sentimentKeywords": list(record.sentiment_keywords or []),
            "frequency": record.frequency,
            "lastRunTime": record.last_run_time,
            "totalCount": int(record.total_count or 0),
        }
    finally:
        db.close()


def save_crawler_config_state(
    *,
    platform: str,
    selected_sources: list[str] | None = None,
    keyword: str,
    competitor_keywords: list[str],
    sentiment_keywords: list[str],
    frequency: str,
    last_run_time: datetime | None,
    total_count: int,
) -> None:
    db = SessionLocal()
    try:
        record = db.query(CrawlerConfigRecord).order_by(CrawlerConfigRecord.id.desc()).first()
        if record is None:
            record = CrawlerConfigRecord()
            db.add(record)
        selected = [str(item or '').strip() for item in (selected_sources or []) if str(item or '').strip()]
        record.platform = ','.join(selected) if selected else platform
        record.keyword = keyword
        record.competitor_keywords = list(competitor_keywords)
        record.sentiment_keywords = list(sentiment_keywords)
        record.frequency = frequency
        record.last_run_time = last_run_time
        record.total_count = int(total_count or 0)
        db.commit()
    finally:
        db.close()


def get_latest_snapshot(keyword: str, prefer_live: bool = True) -> dict[str, Any] | None:
    db = SessionLocal()
    try:
        query = db.query(DashboardSnapshot).filter(DashboardSnapshot.keyword == keyword)
        if prefer_live:
            record = query.filter(DashboardSnapshot.data_origin == "live").order_by(DashboardSnapshot.id.desc()).first()
            if record is None:
                record = query.order_by(DashboardSnapshot.id.desc()).first()
        else:
            record = query.order_by(DashboardSnapshot.id.desc()).first()
        if record is None:
            return None
        return _serialize_snapshot(record)
    finally:
        db.close()


def get_recent_snapshot_details(keyword: str, limit: int = 8) -> list[dict[str, Any]]:
    db = SessionLocal()
    try:
        records = (
            db.query(DashboardSnapshot)
            .filter(DashboardSnapshot.keyword == keyword)
            .order_by(DashboardSnapshot.id.desc())
            .limit(limit)
            .all()
        )
        return [dict(item.raw_detail or {}) for item in reversed(records)]
    finally:
        db.close()


def save_dashboard_snapshot(keyword: str, data_origin: str, raw_detail: dict[str, Any], snapshot: dict[str, Any]) -> None:
    db = SessionLocal()
    try:
        meta_payload = dict(snapshot.get("meta", {}))
        meta_payload["competitor"] = snapshot.get("competitor", {})
        meta_payload["opinion"] = snapshot.get("opinion", {})
        meta_payload["report"] = snapshot.get("report", {})
        record = DashboardSnapshot(
            keyword=keyword,
            data_origin=data_origin,
            raw_detail=raw_detail,
            dashboard_data=snapshot.get("dashboard", {}),
            processing_data=snapshot.get("processing", {}),
            meta_data=meta_payload,
        )
        db.add(record)
        db.commit()
    finally:
        db.close()


async def persist_crawl_result(
    *,
    keyword: str,
    raw_items: list[dict[str, Any]],
    competitor_monitoring: list[dict[str, Any]],
    snapshot: dict[str, Any],
    captured_at: datetime,
) -> dict[str, Any]:
    data_origin = _resolve_data_origin(raw_items)
    db = SessionLocal()
    try:
        raw_pairs = _save_raw_rows(db, keyword, raw_items)
        _save_competitor_rows(db, keyword, competitor_monitoring, data_origin)
        stage_stats = await _save_clean_and_tag_rows(db, keyword, raw_pairs, captured_at)
        _replace_lineage_rows(db, keyword, stage_stats, captured_at)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    save_dashboard_snapshot(keyword, data_origin, snapshot.get("raw_detail", {}), snapshot)
    return {"dataOrigin": data_origin, "stageStats": stage_stats}


def _save_raw_rows(db, keyword: str, raw_items: list[dict[str, Any]]) -> list[tuple[RawData, dict[str, Any]]]:
    pairs: list[tuple[RawData, dict[str, Any]]] = []
    for item in raw_items:
        row = RawData(
            platform=str(item.get("platform", "xiaohongshu") or "xiaohongshu"),
            title=str(item.get("title", "")).strip(),
            content=str(item.get("content", "")).strip(),
            like_count=int(item.get("like_count", item.get("likes", item.get("user_review_count", item.get("hot", 0)))) or 0),
            comment_count=int(item.get("comment_count", item.get("comments", 0)) or 0),
            share_count=int(item.get("share_count", item.get("shares", 0)) or 0),
            publish_time=_parse_datetime(item.get("publish_time") or item.get("captured_at")),
            keyword=keyword,
            data_origin=str(item.get("data_origin", "live")),
        )
        db.add(row)
        pairs.append((row, item))
    db.flush()
    return pairs


def _save_competitor_rows(db, keyword: str, competitor_monitoring: list[dict[str, Any]], data_origin: str) -> None:
    for item in competitor_monitoring:
        brand = str(item.get("brand", "")).strip()
        for product in item.get("products", [])[:6]:
            db.add(
                CompetitorData(
                    brand=brand,
                    keyword=keyword,
                    price=float(product.get("price", 0) or 0),
                    promotion=bool(product.get("promotion")),
                    data_origin=data_origin,
                    platform=str(product.get("platform", "jingdong")),
                    time=_parse_datetime(item.get("captured_at")) or datetime.now(),
                )
            )


async def _save_clean_and_tag_rows(
    db,
    keyword: str,
    raw_pairs: list[tuple[RawData, dict[str, Any]]],
    captured_at: datetime,
) -> dict[str, dict[str, Any]]:
    stage_stats: dict[str, dict[str, Any]] = {
        "raw": {"record_count": len(raw_pairs), "quality_score": 100.0, "status": "ready"},
        "clean": {"record_count": 0, "quality_score": 0.0, "status": "empty"},
        "tag": {"record_count": 0, "quality_score": 0.0, "status": "empty"},
        "metric": {"record_count": 0, "quality_score": 0.0, "status": "empty"},
    }
    if not raw_pairs:
        return stage_stats

    seen_titles: set[str] = set()
    valid_pairs: list[tuple[RawData, dict[str, Any]]] = []
    analysis_payloads: list[dict[str, Any]] = []

    for row, note in raw_pairs:
        title_key = str(row.title or "").strip().lower()
        is_valid = True
        invalid_reason = None
        if title_key and title_key in seen_titles:
            is_valid = False
            invalid_reason = "duplicate"
        elif title_key:
            seen_titles.add(title_key)
        if is_valid and len(str(row.content or "").strip()) < 5:
            is_valid = False
            invalid_reason = "too_short"
        if is_valid and int(row.like_count or 0) > 1000000:
            is_valid = False
            invalid_reason = "abnormal_likes"

        db.add(CleanedData(raw_id=row.id, is_valid=is_valid, invalid_reason=invalid_reason))
        if is_valid:
            valid_pairs.append((row, note))
            comments = [str(item).strip() for item in note.get("comments", []) if str(item).strip()]
            if comments:
                for comment in comments:
                    analysis_payloads.append({"raw_id": row.id, "text": comment})
            else:
                analysis_payloads.append({"raw_id": row.id, "text": f"{row.title or ''} {row.content or ''}".strip()})

    db.flush()

    stage_stats["clean"]["record_count"] = len(valid_pairs)
    stage_stats["clean"]["quality_score"] = round((len(valid_pairs) / len(raw_pairs)) * 100, 1) if raw_pairs else 0.0
    stage_stats["clean"]["status"] = "ready" if valid_pairs else "empty"

    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for item in analysis_payloads:
        grouped[int(item.get("raw_id") or 0)].append(_fast_analyze_text(str(item.get("text", ""))))

    for row, note in valid_pairs:
        result = grouped.get(int(row.id), [])
        if result:
            sentiments = Counter(item.get("sentiment", "neutral") for item in result)
            content_types = Counter(item.get("content_type", "测评") for item in result)
            sentiment = sentiments.most_common(1)[0][0]
            content_type = content_types.most_common(1)[0][0]
        else:
            fallback = await analyze_sentiment_and_type(f"{row.title or ''} {row.content or ''}".strip())
            sentiment = fallback["sentiment"]
            content_type = fallback["content_type"]

        hot_keywords = list({keyword, *[str(item).strip() for item in note.get("tags", []) if str(item).strip()]})
        db.add(
            TagData(
                data_id=row.id,
                sentiment=sentiment,
                category=content_type,
                hot_keywords=hot_keywords,
            )
        )

    db.flush()
    stage_stats["tag"]["record_count"] = len(valid_pairs)
    stage_stats["tag"]["quality_score"] = 100.0 if valid_pairs else 0.0
    stage_stats["tag"]["status"] = "ready" if valid_pairs else "empty"

    metric_count = 3 if valid_pairs else 0
    stage_stats["metric"]["record_count"] = metric_count
    stage_stats["metric"]["quality_score"] = 100.0 if metric_count else 0.0
    stage_stats["metric"]["status"] = "ready" if metric_count else "empty"
    return stage_stats


def _replace_lineage_rows(db, keyword: str, stage_stats: dict[str, dict[str, Any]], captured_at: datetime) -> None:
    db.query(DataLineage).filter(DataLineage.keyword == keyword).delete()
    for stage, stats in stage_stats.items():
        db.add(
            DataLineage(
                keyword=keyword,
                stage=stage,
                record_count=int(stats.get("record_count", 0) or 0),
                quality_score=float(stats.get("quality_score", 0) or 0),
                updated_at=captured_at,
                status=str(stats.get("status", "ready")),
            )
        )


def _resolve_data_origin(notes: Iterable[dict[str, Any]]) -> str:
    notes = list(notes)
    if not notes:
        return "mock"
    return "live" if any(str(item.get("data_origin", "live")) == "live" for item in notes) else "mock"


def _serialize_snapshot(record: DashboardSnapshot) -> dict[str, Any]:
    meta = dict(record.meta_data or {})
    return {
        "keyword": record.keyword,
        "dataOrigin": record.data_origin,
        "raw_detail": dict(record.raw_detail or {}),
        "dashboard": dict(record.dashboard_data or {}),
        "processing": dict(record.processing_data or {}),
        "meta": {
            key: value
            for key, value in meta.items()
            if key not in {"competitor", "opinion", "report"}
        },
        "competitor": dict(meta.get("competitor") or {}),
        "opinion": dict(meta.get("opinion") or {}),
        "report": dict(meta.get("report") or {}),
        "createdAt": record.created_at.isoformat() if record.created_at else "",
    }


def _parse_datetime(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None
