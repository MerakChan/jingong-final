import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Dict, Optional

logger = logging.getLogger(__name__)

_scheduler_task: Optional[asyncio.Task] = None
_scheduler_running: bool = False
_scheduler_interval_seconds: int = 0


async def start_scheduler(config: Any, runner: Callable[[], Awaitable[None]]) -> None:
    """
    启动（或重启）模拟调度器。

    模拟规则：
    - frequency = 30min -> 每 60 秒执行一次
    - frequency = 1h -> 每 120 秒执行一次
    """
    global _scheduler_task, _scheduler_running, _scheduler_interval_seconds

    interval_seconds = _frequency_to_simulated_seconds(getattr(config, "frequency", "30min"))
    _scheduler_interval_seconds = interval_seconds

    if _scheduler_task and not _scheduler_task.done():
        _scheduler_task.cancel()
        try:
            await _scheduler_task
        except asyncio.CancelledError:
            pass

    _scheduler_running = True
    _scheduler_task = asyncio.create_task(_run_loop(interval_seconds, runner))
    logger.info("Crawler scheduler started. frequency=%s simulated_interval=%ss", getattr(config, "frequency", "30min"), interval_seconds)


async def stop_scheduler() -> None:
    global _scheduler_task, _scheduler_running
    _scheduler_running = False

    if _scheduler_task and not _scheduler_task.done():
        _scheduler_task.cancel()
        try:
            await _scheduler_task
        except asyncio.CancelledError:
            pass

    _scheduler_task = None
    logger.info("Crawler scheduler stopped.")


def get_scheduler_state() -> Dict[str, Any]:
    return {
        "running": _scheduler_running,
        "simulatedIntervalSeconds": _scheduler_interval_seconds,
    }


async def _run_loop(interval_seconds: int, runner: Callable[[], Awaitable[None]]) -> None:
    while _scheduler_running:
        await asyncio.sleep(interval_seconds)
        try:
            await runner()
        except Exception as exc:
            logger.exception("Scheduled crawler run failed: %s", exc)


def _frequency_to_simulated_seconds(frequency: str) -> int:
    if frequency == "1h":
        return 120
    return 60


# ---- 兼容已有 crawler 模块辅助函数（供其他文件使用） ----
def build_schedule_meta(task_id: str, interval_minutes: int, last_run_at: datetime) -> Dict[str, Any]:
    next_run_at = last_run_at + timedelta(minutes=interval_minutes)
    return {
        "task_id": task_id,
        "simulated": True,
        "enabled": True,
        "interval_minutes": interval_minutes,
        "last_run_at": to_iso(last_run_at),
        "next_run_at": to_iso(next_run_at),
    }


def build_freshness(last_run_at: datetime, now: datetime) -> Dict[str, Any]:
    age_seconds = max(int((now - last_run_at).total_seconds()), 0)
    if age_seconds <= 10 * 60:
        status = "fresh"
        label = "数据新鲜"
    elif age_seconds <= 30 * 60:
        status = "normal"
        label = "数据可用"
    else:
        status = "stale"
        label = "建议刷新"

    return {
        "status": status,
        "label": label,
        "age_seconds": age_seconds,
    }


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)
