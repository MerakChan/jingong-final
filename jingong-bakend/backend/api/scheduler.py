from fastapi import APIRouter, HTTPException
from backend.crawler.scheduler import scheduler
from backend.api.crawler import crawl_all_data
import asyncio

router = APIRouter(prefix="/scheduler", tags=["scheduler"])


@router.post("/start")
async def start_scheduler(interval_hours: float = 1.0):
    """Start the scheduled crawling task"""
    try:
        # Clear existing tasks
        scheduler.tasks = []
        
        # Add crawl task
        await scheduler.schedule_task(interval_hours, crawl_all_data)
        
        # Start scheduler in background
        asyncio.create_task(scheduler.start())
        
        return {"message": "Scheduler started", "interval_hours": interval_hours}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start scheduler: {str(e)}")


@router.post("/stop")
async def stop_scheduler():
    """Stop the scheduled crawling task"""
    try:
        scheduler.stop()
        return {"message": "Scheduler stopped"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop scheduler: {str(e)}")


@router.get("/status")
async def get_scheduler_status():
    """Get current scheduler status"""
    return {
        "running": scheduler.running,
        "last_run_time": scheduler.last_run_time,
        "task_count": len(scheduler.tasks)
    }