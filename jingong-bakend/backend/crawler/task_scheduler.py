import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from backend.core.database import SessionLocal
from backend.models.crawler import CrawlTask
from backend.crawler.service import fetch_all_data_for_task

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def run_pending_tasks():
    """Reads tasks from DB and executes them."""
    db = SessionLocal()
    try:
        # Fetch tasks (for simplicity, we grab all tasks or specific ones)
        tasks = db.query(CrawlTask).all()
        if not tasks:
            # Create a default task if none exists
            default_task = CrawlTask(keyword="零添加", platform="小红书")
            db.add(default_task)
            db.commit()
            tasks = [default_task]

        for task in tasks:
            logger.info(f"Running crawl task: {task.keyword} on {task.platform}")
            task.status = "running"
            db.commit()
            
            try:
                # Trigger the crawling process
                await fetch_all_data_for_task(task)
                
                task.status = "success"
                task.last_run_time = datetime.now(timezone.utc)
            except Exception as e:
                logger.error(f"Task failed: {e}")
                task.status = "failed"
            
            db.commit()
    except Exception as e:
        logger.error(f"Scheduler loop error: {e}")
    finally:
        db.close()

def start_scheduler():
    if not scheduler.running:
        # Run every 10 minutes as requested
        scheduler.add_job(
            run_pending_tasks,
            trigger=IntervalTrigger(minutes=10),
            id="crawl_task_job",
            replace_existing=True
        )
        scheduler.start()
        logger.info("APScheduler started: Crawl task will run every 10 minutes.")

def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown()
        logger.info("APScheduler stopped.")
