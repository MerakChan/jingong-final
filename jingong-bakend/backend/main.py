import logging
import os
import sys
import asyncio

# Ensure the parent directory is in sys.path so 'backend' can be imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Fix NotImplementedError for asyncio.create_subprocess_exec on Windows
# Note: when running under uvicorn reload, uvicorn might have already created a loop.
# But for Playwright we need ProactorEventLoop.
if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception:
        pass

load_dotenv()

from fastapi import FastAPI

from backend.api import alert, competitor, crawler, dashboard, opinion, report
from backend.core.redis import close_redis, init_redis
from backend.core.database import init_db
from backend.models.crawler import CrawlTask, RawData
from backend.models.dashboard import DashboardSnapshot
from backend.models.report import AIReport
from backend.crawler import api as crawler_module_api
from backend.utils.response import success

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup event
    await init_redis()
    init_db()
    yield
    # Shutdown event
    await close_redis()


app = FastAPI(title="Data Middle Platform", version="0.1.0", lifespan=lifespan)

# Existing routers
app.include_router(crawler.router)
app.include_router(dashboard.router)
app.include_router(competitor.router)
app.include_router(opinion.router)
app.include_router(report.router)
app.include_router(alert.router)

# New enterprise crawler module
app.include_router(crawler_module_api.router)


@app.get("/health")
async def health_check() -> dict:
    return success(data={"status": "ok"})


if __name__ == "__main__":
    import uvicorn
    # Important: Do not use uvloop on windows if you need subprocess (Playwright)
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True, loop="asyncio")
