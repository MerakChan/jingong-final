from datetime import datetime
from typing import Any, Dict, List, Optional
import json
import logging

from backend.services import business_data_service
from backend.utils.ai import generate_insight_report
from backend.core.database import SessionLocal
from backend.models.report import AIReport

logger = logging.getLogger(__name__)


async def get_report_summary() -> Dict[str, Any]:
    snapshot = await business_data_service.get_business_snapshot()
    return snapshot["report"]["summaryData"]


async def generate_report(report_type: str = "daily") -> Dict[str, Any]:
    # Reuse the latest available business snapshot so generating a report
    # does not trigger a full crawl/tagging cycle every time.
    snapshot = await business_data_service.get_business_snapshot(force_refresh=False)
    summary_data = snapshot["report"]["summaryData"]

    html_content = ""
    if int(summary_data.get("totalData", 0) or 0) > 0:
        html_content = await generate_insight_report(json.dumps(summary_data, ensure_ascii=False), report_type)

    # Fallback if AI fails or returns empty
    if not html_content or len(html_content) < 20:
        html_content = business_data_service.build_report_html(snapshot, report_type)

    # Save to DB
    db = SessionLocal()
    try:
        record = AIReport(
            report_type=report_type,
            summary_data=summary_data,
            html_content=html_content
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        report_id = record.id
    except Exception as exc:
        db.rollback()
        logger.exception("Save report failed: %s", exc)
        report_id = None
    finally:
        db.close()

    return {
        "id": report_id,
        "reportType": report_type,
        "summaryData": summary_data,
        "html": html_content,
        "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "alerts": snapshot["report"]["alerts"],
    }


async def get_latest_report(report_type: Optional[str] = None) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        query = db.query(AIReport)
        if report_type:
            query = query.filter(AIReport.report_type == report_type)
        record = query.order_by(AIReport.id.desc()).first()
        return _serialize_report(record)
    finally:
        db.close()


async def list_reports(limit: int = 10) -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        records = db.query(AIReport).order_by(AIReport.id.desc()).limit(limit).all()
        return [_serialize_report(item) for item in records]
    finally:
        db.close()


async def get_report_detail(report_id: int) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        record = db.query(AIReport).filter(AIReport.id == report_id).first()
        return _serialize_report(record)
    finally:
        db.close()


def _serialize_report(record: AIReport | None) -> Dict[str, Any]:
    if record is None:
        return {}
    created_at = record.created_at.strftime("%Y-%m-%d %H:%M") if record.created_at else ""
    return {
        "id": record.id,
        "reportType": record.report_type,
        "summaryData": record.summary_data or {},
        "html": record.html_content,
        "generatedAt": created_at,
    }
