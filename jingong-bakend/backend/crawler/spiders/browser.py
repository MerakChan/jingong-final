import asyncio
import logging
import random
import sys
from asyncio.subprocess import PIPE
from typing import Any, Tuple

logger = logging.getLogger(__name__)

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


async def can_launch_subprocess() -> bool:
    """Playwright 依赖子进程，受限环境下提前探测，避免噪音异常。"""
    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-c",
            "print('ok')",
            stdout=PIPE,
            stderr=PIPE,
        )
        await proc.communicate()
        logger.info(f"Subprocess test returncode: {proc.returncode}")
        return proc.returncode == 0
    except NotImplementedError:
        logger.warning("Subprocess is not supported by current asyncio event loop.")
        return False
    except Exception as e:
        logger.warning(f"can_launch_subprocess failed: {e}")
        return False


async def create_browser_stack(
    headless: bool = True,
) -> Tuple[Any, Any, Any]:
    from playwright.async_api import async_playwright

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=headless)
    context = await browser.new_context(
        user_agent=DEFAULT_UA,
        viewport={"width": 1440, "height": 900},
        locale="zh-CN",
    )
    return playwright, browser, context


async def close_browser_stack(playwright: Any, browser: Any) -> None:
    if browser is not None:
        await browser.close()
    if playwright is not None:
        await playwright.stop()


async def random_delay(page: Any, min_ms: int = 800, max_ms: int = 1600) -> None:
    await page.wait_for_timeout(random.randint(min_ms, max_ms))
