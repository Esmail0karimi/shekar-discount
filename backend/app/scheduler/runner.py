"""زمان‌بند داخلی (APScheduler) — قابل جایگزینی با Celery در استقرار بزرگ.

هر منبع بر اساس `interval_minutes` خودش بررسی می‌شود؛ زمان‌بندی مستقل هر Connector است.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.collectors.registry import run_due_sources
from app.core.config import settings
from app.core.database import SessionLocal

logger = logging.getLogger("shekar.scheduler")
scheduler = BackgroundScheduler(timezone="UTC")


def _job_collect_due() -> None:
    db = SessionLocal()
    try:
        count = run_due_sources(db)
        if count:
            logger.info("collector runs executed: %s", count)
    except Exception:
        logger.exception("collector job failed")
    finally:
        db.close()


def _job_notify_ending_soon() -> None:
    db = SessionLocal()
    try:
        from app.services.notifier import notify_ending_soon

        sent = notify_ending_soon(db, hours=24)
        if sent:
            logger.info("ending-soon notifications sent: %s", sent)
    except Exception:
        logger.exception("ending-soon job failed")
    finally:
        db.close()


def start_scheduler() -> None:
    if not settings.collector_enabled:
        logger.info("collector disabled by config")
        return
    if scheduler.running:
        return
    scheduler.add_job(
        _job_collect_due,
        trigger="interval",
        minutes=5,
        id="collect-due-sources",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        _job_notify_ending_soon,
        trigger="interval",
        hours=6,
        id="notify-ending-soon",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info("scheduler started")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
