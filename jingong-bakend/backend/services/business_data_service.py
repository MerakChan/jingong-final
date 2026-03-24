from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from backend.core.redis import cache_get_json, cache_set_json
from backend.services import crawler_service, storage_service

POSITIVE_WORDS = ["好", "推荐", "放心", "健康", "满意", "回购", "香"]
NEGATIVE_WORDS = ["差", "踩雷", "投诉", "失望", "太贵", "不好", "破损"]
PROMOTION_WORDS = ["折扣", "满减", "秒杀", "优惠", "促销"]
RECIPE_WORDS = ["做法", "菜谱", "凉拌", "红烧", "recipe"]
REVIEW_WORDS = ["测评", "实测", "评测", "开箱", "体验"]
CHINA_TZ = timezone(timedelta(hours=8))


async def get_business_snapshot(force_refresh: bool = False) -> Dict[str, Any]:
    keyword = crawler_service.get_current_keyword()
    cache_key = _snapshot_cache_key(keyword)
    if not force_refresh:
        cached = await cache_get_json(cache_key)
        if cached:
            return cached
        persisted = storage_service.get_latest_snapshot(keyword, prefer_live=True)
        if persisted:
            snapshot = _inflate_persisted_snapshot(persisted)
            await cache_set_json(cache_key, snapshot)
            return snapshot

    raw = await crawler_service.get_detail(force_refresh=force_refresh)
    history = await crawler_service.get_detail_history()
    snapshot = _build_snapshot(raw, history)
    snapshot["raw_detail"] = raw
    latest = storage_service.get_latest_snapshot(keyword, prefer_live=False)
    latest_time = str((latest or {}).get("raw_detail", {}).get("last_updated_at") or "")
    current_time = str(raw.get("last_updated_at") or "")
    if latest is None or latest_time != current_time or latest.get("dataOrigin") != raw.get("data_origin", "live"):
        storage_service.save_dashboard_snapshot(keyword, raw.get("data_origin", "live"), raw, snapshot)
    await cache_set_json(cache_key, snapshot)
    return snapshot



def _snapshot_cache_key(keyword: str) -> str:
    safe_keyword = str(keyword or "酱油").strip().lower().replace(" ", "_")
    return f"business_snapshot:{safe_keyword}"



def _inflate_persisted_snapshot(payload: Dict[str, Any]) -> Dict[str, Any]:
    snapshot = {
        "meta": dict(payload.get("meta") or {}),
        "dashboard": dict(payload.get("dashboard") or {}),
        "processing": dict(payload.get("processing") or {}),
        "competitor": dict(payload.get("competitor") or {}),
        "opinion": dict(payload.get("opinion") or {}),
        "report": dict(payload.get("report") or {}),
        "raw_detail": dict(payload.get("raw_detail") or {}),
    }
    if "dataOrigin" in payload:
        snapshot["meta"]["dataOrigin"] = payload.get("dataOrigin")
    return snapshot



def _build_snapshot(raw: Dict[str, Any], history: List[Dict[str, Any]]) -> Dict[str, Any]:
    documents = _collect_documents(raw)
    tagged_documents = [_tag_document(doc) for doc in documents]
    history_metrics = [_build_history_metric(item) for item in history if item]

    sentiment_percent = _build_sentiment_distribution(tagged_documents)
    content_type_percent = _build_content_type_distribution(tagged_documents)
    comments = _build_comments(tagged_documents)
    platform_ratio = _build_platform_ratio(raw)
    attribution = _build_attribution(raw)
    price_distribution = _build_price_distribution(raw)
    trend_data = _build_trend(history_metrics)
    data_quality = _build_data_quality(documents)
    alerts = _build_alerts(raw, history_metrics, sentiment_percent)
    news_list = _build_market_news(raw, alerts)
    lineage = _build_lineage(documents, tagged_documents, data_quality, attribution, raw.get("last_updated_at"))

    total_data = len(documents)
    hot_words = _build_hot_words(raw)
    positive_rate = sentiment_percent["positive"]
    previous_metric = history_metrics[-2] if len(history_metrics) >= 2 else None
    estimated_gmv = _estimate_gmv(raw, documents)

    return {
        "meta": {
            "lastUpdatedAt": raw.get("last_updated_at"),
            "freshnessLabel": raw.get("freshness_label", "建议刷新"),
            "schedule": raw.get("schedule", {}),
            "dataOrigin": raw.get("data_origin", "live"),
        },
        "dashboard": {
            "todayData": total_data,
            "gmv": estimated_gmv,
            "positiveRate": positive_rate,
            "platformRatio": platform_ratio,
            "trendData": trend_data,
            "priceDistribution": price_distribution,
            "statusText": _build_status_text(raw, alerts, total_data),
            "kpiTodayChange": _build_change_text(total_data, previous_metric["total"] if previous_metric else None),
            "kpiPositiveChange": _build_change_text(positive_rate, previous_metric["positiveRate"] if previous_metric else None, suffix="%"),
            "alerts": alerts,
            "hotWords": hot_words,
        },
        "processing": {
            "dataQuality": data_quality,
            "tagData": {
                "sentiment": sentiment_percent,
                "contentType": content_type_percent,
            },
            "attribution": attribution,
            "lineage": lineage,
            "recordCount": total_data,
            "rawSamples": _build_raw_samples(tagged_documents),
        },
        "competitor": {
            "list": _build_competitor_list(raw),
            "news": news_list,
            "priceDistribution": price_distribution,
        },
        "opinion": {
            "sentimentData": sentiment_percent,
            "hotWords": hot_words,
            "trendData": trend_data,
            "comments": comments,
        },
        "report": {
            "summaryData": {
                "totalData": total_data,
                "positiveRate": positive_rate,
                "hotWords": " / ".join(hot_words[:2]),
            },
            "alerts": alerts,
        },
    }



def _collect_documents(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []

    for item in raw.get("xiaohongshu_notes", []):
        title = str(item.get("title", "")).strip()
        content = str(item.get("content", "")).strip()
        docs.append(
            {
                "source": "xiaohongshu",
                "title": title,
                "content": f"{title} {content}".strip(),
                "engagement": int(item.get("likes", 0) or 0),
                "keyword": str(item.get("keyword", "")).strip(),
            }
        )

    for item in raw.get("douyin_hot", []):
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        docs.append(
            {
                "source": "douyin",
                "title": title,
                "content": title,
                "engagement": int(item.get("hot", 0) or 0),
            }
        )

    for item in raw.get("jingdong_search", []):
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        docs.append(
            {
                "source": "jingdong_search",
                "title": title,
                "content": f"{title} {str(item.get('shop_name', '')).strip()}".strip(),
                "engagement": int(item.get("user_review_count", 0) or 0),
                "keyword": str(item.get("keyword", "")).strip(),
                "price": float(item.get("price", 0) or 0),
            }
        )

    for item in raw.get("baidu_results", []):
        title = str(item.get("title", "")).strip()
        content = str(item.get("content", "")).strip()
        if not title and not content:
            continue
        docs.append(
            {
                "source": "baidu",
                "title": title or "百度结果",
                "content": f"{title} {content}".strip(),
                "engagement": max(0, 1200 - int(item.get("rank", 0) or 0) * 80),
                "keyword": str(item.get("keyword", "")).strip(),
            }
        )

    for brand_entry in raw.get("competitor_monitoring", []):
        brand = str(brand_entry.get("brand", "")).strip()
        for product in brand_entry.get("products", []):
            title = str(product.get("title", "")).strip()
            promotion = "促销中" if product.get("promotion") else "常规价"
            docs.append(
                {
                    "source": "competitor",
                    "title": title,
                    "content": f"{brand} {title} {promotion}".strip(),
                    "engagement": int(product.get("user_review_count", 0) or 0),
                    "brand": brand,
                    "price": float(product.get("price", 0) or 0),
                }
            )

    for item in raw.get("social_discussion", []):
        hot_word = str(item.get("hot_word", "")).strip()
        docs.append(
            {
                "source": "social",
                "title": hot_word,
                "content": hot_word,
                "engagement": int(item.get("discussion_volume", 0) or 0),
            }
        )

    return docs



def _tag_document(doc: Dict[str, Any]) -> Dict[str, Any]:
    text = str(doc.get("content", "")).lower()
    pos_score = sum(1 for word in POSITIVE_WORDS if word in text)
    neg_score = sum(1 for word in NEGATIVE_WORDS if word in text)

    if pos_score > neg_score:
        sentiment = "positive"
    elif neg_score > pos_score:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    if any(word in text for word in PROMOTION_WORDS):
        content_type = "促销"
    elif any(word in text for word in RECIPE_WORDS):
        content_type = "recipe"
    elif any(word in text for word in REVIEW_WORDS):
        content_type = "测评"
    elif doc.get("source") in {"jingdong_search", "competitor"}:
        content_type = "促销"
    else:
        content_type = "测评"

    tagged = dict(doc)
    tagged["sentiment"] = sentiment
    tagged["contentType"] = content_type
    return tagged



def _build_history_metric(raw: Dict[str, Any]) -> Dict[str, Any]:
    docs = [_tag_document(doc) for doc in _collect_documents(raw)]
    sentiment = _build_sentiment_distribution(docs)
    return {
        "time": str(raw.get("last_updated_at") or ""),
        "total": len(docs),
        "positiveRate": sentiment["positive"],
        "negativeRate": sentiment["negative"],
        "brandPrice": _build_brand_price_map(raw),
    }



def _build_sentiment_distribution(tagged_documents: List[Dict[str, Any]]) -> Dict[str, int]:
    total = len(tagged_documents)
    if total <= 0:
        return {"positive": 0, "neutral": 0, "negative": 0}

    counts = Counter(doc.get("sentiment", "neutral") for doc in tagged_documents)
    positive = round(counts.get("positive", 0) * 100 / total)
    negative = round(counts.get("negative", 0) * 100 / total)
    neutral = max(0, 100 - positive - negative)
    return {"positive": positive, "neutral": neutral, "negative": negative}



def _build_content_type_distribution(tagged_documents: List[Dict[str, Any]]) -> Dict[str, int]:
    total = len(tagged_documents)
    if total <= 0:
        return {"测评": 0, "促销": 0, "recipe": 0}

    counts = Counter(doc.get("contentType", "测评") for doc in tagged_documents)
    keys = ["测评", "促销", "recipe"]
    output: Dict[str, int] = {}
    used = 0
    for key in keys[:-1]:
        value = round(counts.get(key, 0) * 100 / total)
        output[key] = value
        used += value
    output[keys[-1]] = max(0, 100 - used)
    return output



def _build_platform_ratio(raw: Dict[str, Any]) -> List[Dict[str, int]]:
    counts = {
        "小红书": len(raw.get("xiaohongshu_notes", [])),
        "京东搜索": len(raw.get("jingdong_search", [])),
        "百度搜索": len(raw.get("baidu_results", [])),
        "抖音热榜": len(raw.get("douyin_hot", [])),
        "竞品监控": sum(len(item.get("products", [])) for item in raw.get("competitor_monitoring", [])),
        "舆情热词": len(raw.get("social_discussion", [])),
    }
    total = sum(counts.values())
    if total <= 0:
        return []

    ratio_list = []
    used = 0
    items = list(counts.items())
    for index, (name, count) in enumerate(items):
        if index < len(items) - 1:
            value = round(count * 100 / total)
            used += value
        else:
            value = max(0, 100 - used)
        ratio_list.append({"name": name, "value": value})
    return ratio_list



def _build_attribution(raw: Dict[str, Any]) -> Dict[str, int]:
    scores = {
        "douyin": sum(int(item.get("hot", 0) or 0) for item in raw.get("douyin_hot", [])),
        "xiaohongshu": sum(int(item.get("likes", 0) or 0) for item in raw.get("xiaohongshu_notes", [])),
        "jingdong": sum(int(item.get("user_review_count", 0) or 0) for item in raw.get("jingdong_search", [])),
        "baidu": sum(max(0, 1200 - int(item.get("rank", 0) or 0) * 80) for item in raw.get("baidu_results", [])),
        "competitor": sum(
            int(product.get("user_review_count", 0) or 0)
            for item in raw.get("competitor_monitoring", [])
            for product in item.get("products", [])
        ),
    }
    total = sum(scores.values())
    if total <= 0:
        return {"douyin": 0, "xiaohongshu": 0, "jingdong": 0, "baidu": 0, "competitor": 0}

    result: Dict[str, int] = {}
    used = 0
    keys = ["douyin", "xiaohongshu", "jingdong", "baidu", "competitor"]
    for index, key in enumerate(keys):
        if index < len(keys) - 1:
            value = round(scores[key] * 100 / total)
            used += value
        else:
            value = max(0, 100 - used)
        result[key] = value
    return result



def _build_price_distribution(raw: Dict[str, Any]) -> Dict[str, Any]:
    categories: List[str] = []
    values: List[float] = []
    for item in raw.get("competitor_monitoring", []):
        brand = str(item.get("brand", "")).strip()
        avg_price = float(item.get("summary", {}).get("avg_price", 0) or 0)
        if brand and avg_price > 0:
            categories.append(brand)
            values.append(round(avg_price, 2))
    return {"categories": categories, "values": values, "series": [{"name": "竞品均价", "data": values}]}



def _build_trend(history_metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not history_metrics:
        return {"categories": [], "values": []}

    recent = history_metrics[-8:]
    categories = [_format_history_label(item["time"]) for item in recent]
    values = [item["total"] for item in recent]
    return {"categories": categories, "values": values}



def _build_data_quality(documents: List[Dict[str, Any]]) -> Dict[str, int]:
    if not documents:
        return {"duplicateRate": 0, "abnormalRate": 0, "fillRate": 0}

    titles = [str(doc.get("title", "")).strip().lower() for doc in documents if doc.get("title")]
    duplicate_count = max(len(titles) - len(set(titles)), 0)
    duplicate_rate = round(duplicate_count * 100 / len(documents))

    abnormal_count = 0
    for doc in documents:
        engagement = int(doc.get("engagement", 0) or 0)
        price_val = float(doc.get("price", 0) or 0)
        if engagement < 0 or engagement > 10000000 or (doc.get("source") in {"jingdong_search", "competitor"} and price_val <= 0):
            abnormal_count += 1
    abnormal_rate = round(abnormal_count * 100 / len(documents))

    expected_fields = len(documents) * 3
    filled_fields = 0
    for doc in documents:
        for field in ("source", "title", "content"):
            if str(doc.get(field, "")).strip():
                filled_fields += 1
    fill_rate = round(filled_fields * 100 / expected_fields) if expected_fields else 0

    return {
        "duplicateRate": min(duplicate_rate, 100),
        "abnormalRate": min(abnormal_rate, 100),
        "fillRate": min(fill_rate, 100),
    }



def _build_lineage(
    documents: List[Dict[str, Any]],
    tagged_documents: List[Dict[str, Any]],
    data_quality: Dict[str, int],
    attribution: Dict[str, int],
    updated_at: str | None,
) -> Dict[str, Any]:
    raw_count = len(documents)
    duplicate_rate = int(data_quality.get("duplicateRate", 0) or 0)
    abnormal_rate = int(data_quality.get("abnormalRate", 0) or 0)
    fill_rate = int(data_quality.get("fillRate", 0) or 0)
    clean_ratio = max(0, 100 - duplicate_rate - abnormal_rate)
    clean_count = round(raw_count * clean_ratio / 100)
    tag_count = len(tagged_documents)
    metric_count = len([key for key, value in attribution.items() if int(value or 0) > 0])
    metric_count = metric_count or (1 if tag_count > 0 else 0)

    quality_score = round(clean_ratio * 0.4 + fill_rate * 0.6, 1)
    nodes = [
        {
            "id": "raw",
            "name": "原始数据",
            "description": "采集小红书、京东搜索、百度搜索、竞品商品与舆情热词的原始记录。",
            "recordCount": raw_count,
            "qualityScore": 100 if raw_count > 0 else 0,
            "status": "ready" if raw_count > 0 else "empty",
            "updatedAt": updated_at,
        },
        {
            "id": "clean",
            "name": "清洗数据",
            "description": f"去重 {duplicate_rate}% / 异常 {abnormal_rate}% / 填充 {fill_rate}%",
            "recordCount": clean_count,
            "qualityScore": quality_score if clean_count > 0 else 0,
            "status": "ready" if clean_count > 0 else "empty",
            "updatedAt": updated_at,
        },
        {
            "id": "tag",
            "name": "标签数据",
            "description": "基于规则与 AI 兜底策略完成情感倾向与内容类型标注。",
            "recordCount": tag_count,
            "qualityScore": 100 if tag_count > 0 else 0,
            "status": "ready" if tag_count > 0 else "empty",
            "updatedAt": updated_at,
        },
        {
            "id": "metric",
            "name": "指标数据",
            "description": "汇总转化归因、情感趋势、竞品价格与预警指标。",
            "recordCount": metric_count,
            "qualityScore": 100 if metric_count > 0 else 0,
            "status": "ready" if metric_count > 0 else "empty",
            "updatedAt": updated_at,
        },
    ]
    edges = [
        {"from": "raw", "to": "clean", "rule": "去重与异常过滤"},
        {"from": "clean", "to": "tag", "rule": "智能打标"},
        {"from": "tag", "to": "metric", "rule": "指标聚合"},
    ]
    return {
        "nodes": nodes,
        "edges": edges,
        "activeNodeId": "clean" if clean_count > 0 else "raw",
    }



def _build_alerts(raw: Dict[str, Any], history_metrics: List[Dict[str, Any]], sentiment_percent: Dict[str, int]) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []
    previous_metric = history_metrics[-2] if len(history_metrics) >= 2 else None

    if previous_metric:
        current_prices = _build_brand_price_map(raw)
        for brand, current_price in current_prices.items():
            previous_price = previous_metric["brandPrice"].get(brand)
            if previous_price and previous_price > 0:
                diff_rate = (current_price - previous_price) / previous_price
                if diff_rate <= -0.2:
                    alerts.append(
                        {
                            "type": "price",
                            "title": f"{brand} 价格较上次下降超过 20%",
                            "summary": f"当前均价 {current_price:.1f} 元，上次为 {previous_price:.1f} 元，建议关注促销动作。",
                        }
                    )

        if sentiment_percent["negative"] - previous_metric["negativeRate"] >= 15:
            alerts.append(
                {
                    "type": "opinion",
                    "title": "负面舆情较上次明显提升",
                    "summary": f"当前负面占比 {sentiment_percent['negative']}%，较上次提升 {sentiment_percent['negative'] - previous_metric['negativeRate']} 个百分点。",
                }
            )

    if not alerts and raw.get("social_discussion"):
        hottest = max(raw.get("social_discussion", []), key=lambda item: int(item.get("discussion_volume", 0) or 0))
        alerts.append(
            {
                "type": "attention",
                "title": f"热词“{hottest.get('hot_word', '')}”讨论升温",
                "summary": f"当前讨论量 {int(hottest.get('discussion_volume', 0) or 0)}，建议同步关注内容投放与话题策略。",
            }
        )

    return alerts[:3]



def _build_market_news(raw: Dict[str, Any], alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    today = datetime.now().strftime("%Y-%m-%d")
    news: List[Dict[str, Any]] = []

    for index, alert in enumerate(alerts, start=1):
        news.append(
            {
                "id": index,
                "title": alert["title"],
                "summary": alert["summary"],
                "source": "预警引擎",
                "date": today,
                "tag": "预警",
            }
        )

    start = len(news) + 1
    for offset, item in enumerate(raw.get("social_discussion", [])[:3], start=start):
        word = str(item.get("hot_word", "")).strip()
        volume = int(item.get("discussion_volume", 0) or 0)
        if not word:
            continue
        news.append(
            {
                "id": offset,
                "title": f"热词“{word}”进入重点监控",
                "summary": f"当前实时讨论量约 {volume}，可联动小红书内容与竞品动态进行追踪。",
                "source": "舆情监测",
                "date": today,
                "tag": "舆情",
            }
        )

    for offset, item in enumerate(raw.get("baidu_results", [])[:3], start=len(news) + 1):
        title = str(item.get("title", "")).strip()
        summary = str(item.get("content", "")).strip()
        if not title:
            continue
        news.append(
            {
                "id": offset,
                "title": title,
                "summary": summary or "百度搜索返回的实时结果",
                "source": "百度搜索",
                "date": today,
                "tag": "搜索",
            }
        )

    return news



def _build_competitor_list(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    competitor_list: List[Dict[str, Any]] = []
    for index, item in enumerate(raw.get("competitor_monitoring", []), start=1):
        summary = item.get("summary", {})
        avg_price = float(summary.get("avg_price", 0) or 0)
        avg_reviews = int(summary.get("avg_user_review_count", 0) or 0)
        competitor_list.append(
            {
                "id": index,
                "name": str(item.get("brand", "")).strip() or f"竞品{index}",
                "price": avg_price,
                "displayPrice": f"{avg_price:.2f}" if avg_price > 0 else "--",
                "reviewCount": _format_review_count(avg_reviews),
                "platforms": ["jd"],
                "promotionCount": int(summary.get("promotion_hit_count", 0) or 0),
                "productCount": int(summary.get("product_count", 0) or 0),
            }
        )
    return competitor_list



def _build_hot_words(raw: Dict[str, Any]) -> List[str]:
    words = [str(item.get("hot_word", "")).strip() for item in raw.get("social_discussion", []) if item.get("hot_word")]
    if words:
        return words
    config = raw.get("config", {})
    return [str(item).strip() for item in config.get("hot_words", []) if str(item).strip()]



def _build_comments(tagged_documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    comments: List[Dict[str, Any]] = []
    xhs_docs = [doc for doc in tagged_documents if doc.get("source") == "xiaohongshu"]
    jd_docs = [doc for doc in tagged_documents if doc.get("source") in {"jingdong_search", "competitor"}]

    for index, doc in enumerate(xhs_docs[:4], start=1):
        text = str(doc.get("content", "")).strip()
        if text:
            comments.append(
                {
                    "user": f"小红书用户{index}",
                    "content": text,
                    "sentiment": doc.get("sentiment", "neutral"),
                    "tags": _extract_tags(text),
                }
            )

    for index, doc in enumerate(jd_docs[:3], start=len(comments) + 1):
        text = str(doc.get("content", "")).strip()
        if text:
            comments.append(
                {
                    "user": f"电商用户{index}",
                    "content": text,
                    "sentiment": doc.get("sentiment", "neutral"),
                    "tags": _extract_tags(text),
                }
            )

    return comments



def _extract_tags(text: str) -> List[str]:
    tags = []
    for word in ["零添加", "有机酱油", "减盐", "配料表", "健康"]:
        if word in text:
            tags.append(word)
    return tags



def _build_change_text(current: int, previous: int | None, suffix: str = "") -> str:
    if previous is None:
        return "首次采集"
    if previous == 0:
        return "无对比基线"

    diff_rate = ((current - previous) / previous) * 100
    sign = "+" if diff_rate >= 0 else ""
    return f"{sign}{diff_rate:.1f}{suffix}"



def _format_review_count(value: int) -> str:
    if value >= 10000:
        return f"{value / 10000:.1f}w+"
    if value >= 1000:
        return f"{round(value / 1000, 1)}k+"
    return str(max(value, 0))



def _build_brand_price_map(raw: Dict[str, Any]) -> Dict[str, float]:
    result: Dict[str, float] = {}
    for item in raw.get("competitor_monitoring", []):
        brand = str(item.get("brand", "")).strip()
        avg_price = float(item.get("summary", {}).get("avg_price", 0) or 0)
        if brand and avg_price > 0:
            result[brand] = avg_price
    return result



def _format_history_label(raw: str) -> str:
    if not raw:
        return "--"
    try:
        normalized = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(CHINA_TZ).strftime("%H:%M")
    except ValueError:
        return raw[-5:]



def _estimate_gmv(raw: Dict[str, Any], documents: List[Dict[str, Any]]) -> str:
    jd_score = sum(
        int(product.get("user_review_count", 0) or 0)
        for item in raw.get("competitor_monitoring", [])
        for product in item.get("products", [])
    )
    jd_score += sum(int(item.get("user_review_count", 0) or 0) for item in raw.get("jingdong_search", []))
    social_score = sum(
        int(doc.get("engagement", 0) or 0)
        for doc in documents
        if doc.get("source") in {"xiaohongshu", "social", "baidu"}
    )
    gmv_value = int(jd_score * 0.35 + social_score * 0.08)
    if gmv_value <= 0:
        return "0"
    if gmv_value >= 10000:
        return f"{gmv_value / 10000:.1f}w"
    return str(gmv_value)



def _build_raw_samples(tagged_documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    source_label = {
        "xiaohongshu": "小红书",
        "jingdong_search": "京东搜索",
        "competitor": "竞品监控",
        "baidu": "百度搜索",
        "douyin": "抖音热榜",
        "social": "舆情",
    }
    samples: List[Dict[str, Any]] = []
    for index, doc in enumerate(tagged_documents[:10], start=1):
        text = str(doc.get("content", "")).strip()
        if not text:
            continue
        samples.append(
            {
                "id": index,
                "source": source_label.get(str(doc.get("source", "")), "未知"),
                "title": str(doc.get("title", "")).strip() or "无标题",
                "content": text[:120],
                "engagement": int(doc.get("engagement", 0) or 0),
                "sentiment": str(doc.get("sentiment", "neutral")),
                "contentType": str(doc.get("contentType", "测评")),
            }
        )
    return samples



def build_report_html(snapshot: Dict[str, Any], report_type: str) -> str:
    report = snapshot["report"]
    competitor_items = snapshot["competitor"]["list"]
    opinion = snapshot["opinion"]
    total_data = report["summaryData"]["totalData"]
    positive_rate = report["summaryData"]["positiveRate"]

    if total_data <= 0:
        return (
            '<div class="rich-h3">一、数据状态</div>'
            '<div class="rich-p">当前尚未抓取到可用数据，请先在数据源配置页设置关键词并执行抓取任务。</div>'
        )

    top_brand = competitor_items[0]["name"] if competitor_items else "竞品数据不足"
    top_hot_word = opinion["hotWords"][0] if opinion["hotWords"] else "暂无热词"
    alert_text = report["alerts"][0]["summary"] if report["alerts"] else "当前未发现明显异常，可继续关注下一次抓取结果。"

    if report_type == "weekly":
        sections = [
            ("一、周度概览", f"本周累计处理 {total_data} 条数据，正向情感占比 {positive_rate}%，已覆盖小红书内容、京东搜索、百度搜索、竞品商品与舆情热词。"),
            ("二、竞品动态", f"当前重点竞品为 {top_brand}，建议继续跟踪价格、促销与评论变化。"),
            ("三、舆情焦点", f"当前最受关注的热词为“{top_hot_word}”，可结合百度搜索热度与内容投放同步调整。"),
            ("四、行动建议", alert_text),
        ]
    else:
        sections = [
            ("一、当日概览", f"本次抓取共获得 {total_data} 条可用数据，正向情感占比 {positive_rate}%。"),
            ("二、竞品动态", f"当前重点竞品为 {top_brand}，可重点关注价格带与促销密度变化。"),
            ("三、舆情焦点", f"实时热词聚焦“{top_hot_word}”，建议结合百度搜索结果快速承接内容策略。"),
            ("四、行动建议", alert_text),
        ]

    html_parts = []
    for title, text in sections:
        html_parts.append(f'<div class="rich-h3">{title}</div>')
        html_parts.append(f'<div class="rich-p">{text}</div>')
    return "".join(html_parts)



def _build_status_text(raw: Dict[str, Any], alerts: List[Dict[str, Any]], total_data: int) -> str:
    if alerts:
        return alerts[0]["title"]
    source_status = dict(raw.get("source_status") or {})
    if source_status.get("xiaohongshu") == "blocked":
        parts = []
        if source_status.get("jingdong") == "live":
            parts.append("京东搜索")
        if source_status.get("baidu") == "live":
            parts.append("百度搜索")
        if source_status.get("douyin") == "live":
            parts.append("抖音热榜")
        if source_status.get("competitor") == "live":
            parts.append("竞品监控")
        if source_status.get("social") == "live":
            parts.append("舆情热词")
        if parts:
            return f"小红书当前被反爬，已展示{'、'.join(parts)}实时数据"
        return "小红书当前被反爬，请改用登录态或第三方接口"
    if total_data:
        return "已完成多源数据抓取与组装"
    return "等待执行抓取任务"
