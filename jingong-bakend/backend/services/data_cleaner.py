import logging
from typing import List, Dict, Any
from backend.utils.ai import analyze_sentiment_and_type

logger = logging.getLogger(__name__)

async def clean_and_standardize_data(douyin: List[Dict], xhs: List[Dict], competitor: List[Dict], social: List[Dict]) -> List[Dict[str, Any]]:
    """
    数据清洗流程（标准流程）
    原始数据 -> 清洗 -> 标准化 -> 存储
    """
    raw_docs = []
    
    # 1. 收集并初步标准化 (不同平台 -> 统一格式)
    for item in douyin:
        raw_docs.append({
            "source": "douyin",
            "title": str(item.get("title", "")).strip(),
            "content": str(item.get("title", "")).strip(),
            "engagement": int(item.get("hot", 0) or 0),
            "brand": "",
            "price": "0",
        })
        
    for item in xhs:
        raw_docs.append({
            "source": "xiaohongshu",
            "title": str(item.get("title", "")).strip(),
            "content": str(item.get("content", "")).strip(),
            "engagement": int(item.get("likes", 0) or 0),
            "brand": "",
            "price": "0",
        })
        
    for brand_entry in competitor:
        brand = str(brand_entry.get("brand", "")).strip()
        for product in brand_entry.get("products", []):
            raw_docs.append({
                "source": "jingdong",
                "title": str(product.get("title", "")).strip(),
                "content": str(product.get("promotion", "")).strip(),
                "engagement": int(product.get("user_review_count", 0) or 0),
                "brand": brand,
                "price": str(product.get("price", "0")).replace("￥", "").strip(),
            })
            
    for item in social:
        hot_word = str(item.get("hot_word", "")).strip()
        raw_docs.append({
            "source": "social",
            "title": hot_word,
            "content": hot_word,
            "engagement": int(item.get("discussion_volume", 0) or 0),
            "brand": "",
            "price": "0",
        })
        
    cleaned_docs = []
    seen_signatures = set()
    
    for doc in raw_docs:
        # 1. 字段补全 (缺失字段填默认值)
        title = doc["title"]
        content = doc["content"]
        if not title and content:
            title = content[:20]
        if not content and title:
            content = title
            
        doc["title"] = title or "默认标题"
        doc["content"] = content or "默认内容"
        doc["brand"] = doc["brand"] or "未知品牌"
        
        # 2. 异常处理
        # 价格异常 (0 或负数 -> 设为默认0)
        try:
            price_val = float(doc["price"])
            if price_val <= 0:
                doc["price"] = "0"
        except ValueError:
            doc["price"] = "0"
            
        # 热度异常 (过大)
        if doc["engagement"] < 0:
            doc["engagement"] = 0
        elif doc["engagement"] > 10000000:
            doc["engagement"] = 10000000  # 封顶
            
        # 3. 去重 (根据 title / content 去重)
        signature = f"{doc['source']}_{doc['title']}_{doc['content']}"
        if signature in seen_signatures:
            continue
        seen_signatures.add(signature)
        
        cleaned_docs.append(doc)
        
    # 4. 使用AI标签完成情感分析如正面/负面/中性 和 内容分类
    # 在这里我们为了防止并发过多被限制或太慢，先做简单AI标记，后续实际应用可批量或异步
    for doc in cleaned_docs:
        tags = await analyze_sentiment_and_type(doc["content"])
        doc["sentiment"] = tags["sentiment"]
        doc["content_type"] = tags["content_type"]
        
    return cleaned_docs
