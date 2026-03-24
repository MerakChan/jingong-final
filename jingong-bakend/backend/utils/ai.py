import json
import logging
from typing import Any

from openai import AsyncOpenAI

from backend.core.config import settings

logger = logging.getLogger(__name__)

POSITIVE_HINTS = ("好", "推荐", "回购", "满意", "健康", "放心", "划算", "香")
NEGATIVE_HINTS = ("差", "踩雷", "失望", "投诉", "破损", "不好", "太咸", "太贵")
PROMOTION_HINTS = ("折扣", "满减", "促销", "优惠", "秒杀")
RECIPE_HINTS = ("做法", "菜谱", "凉拌", "红烧", "recipe")
REVIEW_HINTS = ("测评", "开箱", "体验", "评测", "实测")
_missing_key_logged = False


def _llm_available() -> bool:
    return bool(settings.ai_api_key and settings.ai_api_key != "YOUR_API_KEY")


async def call_llm(prompt: str, system_prompt: str = "你是一位专业的数据分析师。") -> str:
    global _missing_key_logged
    if not _llm_available():
        if not _missing_key_logged:
            logger.warning("AI API key is not configured, using local fallback.")
            _missing_key_logged = True
        return ""

    try:
        client = AsyncOpenAI(api_key=settings.ai_api_key, base_url=settings.ai_base_url)
        response = await client.chat.completions.create(
            model=settings.ai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=1200,
        )
        return (response.choices[0].message.content or "").strip()
    except Exception as exc:
        logger.exception("LLM call failed: %s", exc)
        return ""


def _local_sentiment(text: str) -> str:
    lowered = str(text or "").lower()
    pos_score = sum(1 for word in POSITIVE_HINTS if word in lowered)
    neg_score = sum(1 for word in NEGATIVE_HINTS if word in lowered)
    if pos_score > neg_score:
        return "positive"
    if neg_score > pos_score:
        return "negative"
    return "neutral"


def _local_content_type(text: str) -> str:
    lowered = str(text or "").lower()
    if any(word in lowered for word in PROMOTION_HINTS):
        return "促销"
    if any(word in lowered for word in RECIPE_HINTS):
        return "recipe"
    if any(word in lowered for word in REVIEW_HINTS):
        return "测评"
    return "测评"


def _local_analysis(text: str) -> dict[str, str]:
    return {
        "sentiment": _local_sentiment(text),
        "content_type": _local_content_type(text),
    }


def _clean_response_block(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned.removeprefix("```json").strip()
    elif cleaned.startswith("```html"):
        cleaned = cleaned.removeprefix("```html").strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned.removeprefix("```").strip()
    if cleaned.endswith("```"):
        cleaned = cleaned.removesuffix("```").strip()
    return cleaned


def _extract_report_fragment(text: str) -> str:
    cleaned = _clean_response_block(text)
    if not cleaned:
        return ""

    lowered = cleaned.lower()
    if "<body" in lowered:
        start = lowered.find("<body")
        start = cleaned.find(">", start)
        end = lowered.rfind("</body>")
        if start != -1:
            cleaned = cleaned[start + 1:end if end != -1 else None].strip()

    for tag in ("<!doctype", "<html", "</html>", "<head", "</head>", "<body", "</body>", "<style", "</style>", "<script", "</script>"):
        if tag in cleaned.lower():
            cleaned = _strip_tag_block(cleaned, tag)

    return cleaned.strip()


def _strip_tag_block(text: str, tag_prefix: str) -> str:
    lowered = text.lower()
    prefix = tag_prefix.lower()
    while prefix in lowered:
        start = lowered.find(prefix)
        if start == -1:
            break
        if prefix.startswith("</"):
            end = lowered.find(">", start)
            if end == -1:
                break
            text = text[:start] + text[end + 1:]
        else:
            tag_name = prefix[1:].split(">")[0]
            close_tag = f"</{tag_name.split()[0]}>"
            open_end = lowered.find(">", start)
            if open_end == -1:
                break
            close_start = lowered.find(close_tag, open_end + 1)
            if close_start == -1:
                text = text[:start] + text[open_end + 1:]
            else:
                text = text[:start] + text[close_start + len(close_tag):]
        lowered = text.lower()
    return text


async def analyze_sentiment_and_type(text: str) -> dict[str, str]:
    if not _llm_available():
        return _local_analysis(text)

    system_prompt = (
        "你是文本分类助手。请根据输入文本判断情感倾向和内容类型，"
        "只返回 JSON，格式为 {\"sentiment\": \"positive|neutral|negative\", \"content_type\": \"测评|促销|recipe\"}。"
    )
    response = await call_llm(text, system_prompt)
    if response:
        try:
            parsed = json.loads(_clean_response_block(response))
            sentiment = parsed.get("sentiment")
            content_type = parsed.get("content_type")
            if sentiment in {"positive", "neutral", "negative"} and content_type in {"测评", "促销", "recipe"}:
                return {"sentiment": sentiment, "content_type": content_type}
        except json.JSONDecodeError:
            logger.info("LLM response is not valid JSON, using local fallback.")

    return _local_analysis(text)


async def batch_analyze_comments(comments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = [
        {
            "index": index,
            "raw_id": item.get("raw_id"),
            "text": str(item.get("text", "")),
        }
        for index, item in enumerate(comments)
    ]
    if not normalized:
        return []

    if not _llm_available():
        return [
            {
                "raw_id": item["raw_id"],
                "text": item["text"],
                **_local_analysis(item["text"]),
            }
            for item in normalized
        ]

    system_prompt = (
        "你是文本分类助手。请对输入的评论数组逐条判断情感倾向和内容类型，"
        "只返回 JSON 数组。每个元素格式为 "
        "{\"index\": 数字, \"sentiment\": \"positive|neutral|negative\", "
        "\"content_type\": \"测评|促销|recipe\"}。"
    )
    prompt_payload = [{"index": item["index"], "text": item["text"]} for item in normalized]
    response = await call_llm(json.dumps(prompt_payload, ensure_ascii=False), system_prompt)
    if response:
        try:
            parsed = json.loads(_clean_response_block(response))
            if isinstance(parsed, dict):
                parsed = parsed.get("results", [])
            result_map = {}
            if isinstance(parsed, list):
                for item in parsed:
                    if not isinstance(item, dict):
                        continue
                    idx = item.get("index")
                    sentiment = item.get("sentiment")
                    content_type = item.get("content_type")
                    if (
                        isinstance(idx, int)
                        and sentiment in {"positive", "neutral", "negative"}
                        and content_type in {"测评", "促销", "recipe"}
                    ):
                        result_map[idx] = {
                            "sentiment": sentiment,
                            "content_type": content_type,
                        }
            if result_map:
                return [
                    {
                        "raw_id": item["raw_id"],
                        "text": item["text"],
                        **result_map.get(item["index"], _local_analysis(item["text"])),
                    }
                    for item in normalized
                ]
        except json.JSONDecodeError:
            logger.info("LLM batch response is not valid JSON, using local fallback.")

    return [
        {
            "raw_id": item["raw_id"],
            "text": item["text"],
            **_local_analysis(item["text"]),
        }
        for item in normalized
    ]


async def generate_insight_report(data_summary: dict[str, Any] | str, report_type: str) -> str:
    if not _llm_available():
        return ""

    summary_text = data_summary if isinstance(data_summary, str) else json.dumps(data_summary, ensure_ascii=False)
    system_prompt = (
        "你是一位营销数据分析专家。请用 HTML 片段输出一份报告，"
        "至少包含 数据概览、竞品动态、舆情焦点、行动建议 四段，"
        "每段使用 <div class=\"rich-h3\">标题</div><div class=\"rich-p\">内容</div>。"
    )
    prompt = f"报告类型：{report_type}\n数据摘要：\n{summary_text}"
    response = await call_llm(prompt, system_prompt)
    cleaned = _extract_report_fragment(response)
    return cleaned
