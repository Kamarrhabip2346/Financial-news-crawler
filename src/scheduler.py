import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from src.config import load_config
from src.pipeline import run_crawl

logger = logging.getLogger(__name__)


def start_scheduler(config_path: str = "config.json", db_path: str = "crawler.db") -> None:
    config = load_config(config_path)
    interval = config["schedule_interval_minutes"]

    scheduler = BlockingScheduler()

    def job():
        logger.info("Scheduled crawl starting...")
        current_config = load_config(config_path)
        run_crawl(current_config, db_path)
        logger.info("Scheduled crawl complete.")

    # Run immediately on start
    job()

    scheduler.add_job(job, "interval", minutes=interval)
    logger.info(f"Scheduler started — crawling every {interval} minutes. Press Ctrl+C to stop.")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")
