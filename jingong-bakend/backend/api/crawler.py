import logging

from fastapi import APIRouter

from backend.schemas.crawler import CrawlerConfigSaveRequest
from backend.services import crawler_service
from backend.utils.response import success

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/crawler", tags=["crawler-config"])


def _error(message: str, code: int = 1) -> dict:
    return {
        "code": code,
        "message": message,
        "data": {},
    }


@router.get("/config")
async def get_crawler_config() -> dict:
    try:
        data = await crawler_service.get_config()
        return success(data=data)
    except Exception as exc:
        logger.exception("Get crawler config failed: %s", exc)
        return _error("get config failed")


@router.get("/detail")
async def get_crawler_detail() -> dict:
    try:
        data = await crawler_service.get_detail_summary()
        return success(data=data)
    except Exception as exc:
        logger.exception("Get crawler detail failed: %s", exc)
        return _error("get crawler detail failed")


@router.get("/sources")
async def get_crawler_sources() -> dict:
    try:
        data = await crawler_service.get_source_options()
        return success(data=data)
    except Exception as exc:
        logger.exception("Get crawler sources failed: %s", exc)
        return _error("get crawler sources failed")


@router.post("/config")
async def save_crawler_config(payload: CrawlerConfigSaveRequest) -> dict:
    try:
        data = await crawler_service.save_config(payload)
        return success(data=data)
    except ValueError as exc:
        return _error(str(exc), code=4001)
    except Exception as exc:
        logger.exception("Save crawler config failed: %s", exc)
        return _error("save config failed")


@router.post("/run")
async def run_crawler() -> dict:
    try:
        status = await crawler_service.get_status()
        if status.get("taskRunning"):
            return _error("crawler task is already running", code=4002)
        increment = await crawler_service.run_once(source="manual")
        return success(data={"status": "finished", "increment": increment})
    except Exception as exc:
        logger.exception("Run crawler failed: %s", exc)
        return _error("run crawler failed")


@router.get("/status")
async def get_crawler_status() -> dict:
    try:
        data = await crawler_service.get_status()
        return success(data=data)
    except Exception as exc:
        logger.exception("Get crawler status failed: %s", exc)
        return _error("get crawler status failed")


@router.post("/scheduler/stop")
async def stop_crawler_scheduler() -> dict:
    try:
        data = await crawler_service.stop_scheduler_task()
        return success(data=data)
    except Exception as exc:
        logger.exception("Stop crawler scheduler failed: %s", exc)
        return _error("stop crawler scheduler failed")
