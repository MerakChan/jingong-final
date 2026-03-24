from fastapi import APIRouter, Query

from backend.schemas.report import ReportRequest
from backend.services import report_service
from backend.utils.response import success

router = APIRouter(prefix="/api/report", tags=["report"])


@router.get("/summary")
async def get_report_summary() -> dict:
    data = await report_service.get_report_summary()
    return success(data=data)


@router.post("/generate")
async def generate_report(payload: ReportRequest) -> dict:
    data = await report_service.generate_report(payload.reportType)
    return success(data=data)


@router.get("/latest")
async def get_latest_report(reportType: str = Query(default="")) -> dict:
    data = await report_service.get_latest_report(report_type=reportType or None)
    return success(data=data)


@router.get("/list")
async def get_report_list(limit: int = Query(default=10, ge=1, le=50)) -> dict:
    data = await report_service.list_reports(limit=limit)
    return success(data=data)


@router.get("/{report_id}")
async def get_report_detail(report_id: int) -> dict:
    data = await report_service.get_report_detail(report_id=report_id)
    return success(data=data)
