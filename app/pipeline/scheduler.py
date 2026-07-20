import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.pipeline.tasks import run_learning_pipeline

logger = structlog.get_logger()

scheduler = AsyncIOScheduler()

def start_scheduler() -> None:
    """Configures cron triggers and starts the background task scheduler."""
    logger.info("starting_background_scheduler")
    
    # Register the nightly pipeline learning job at 02:00 AM daily
    scheduler.add_job(
        run_learning_pipeline,
        trigger="cron",
        hour=2,
        minute=0,
        id="learning_pipeline_job",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("scheduler_started_with_job", job_id="learning_pipeline_job", schedule="02:00 AM daily")

def stop_scheduler() -> None:
    """Safely shuts down the scheduler."""
    logger.info("stopping_background_scheduler")
    if scheduler.running:
        scheduler.shutdown()
        logger.info("scheduler_stopped")
