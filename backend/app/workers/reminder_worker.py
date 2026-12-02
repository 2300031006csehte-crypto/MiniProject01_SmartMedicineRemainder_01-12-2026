"""Dedicated APScheduler background worker for MediPal reminder scheduling and notifications.

Run persistently as its own process (e.g., on Render as a Background Worker):
    python -m app.workers.reminder_worker
"""

import logging
import signal
import sys

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import get_settings
from app.database import SessionLocal
from app.services.notification_service import process_reminder_cycle

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("medipal.worker")


def run_once() -> dict[str, int]:
    """Execute one database-backed reminder and notification cycle safely."""
    db = SessionLocal()
    try:
        stats = process_reminder_cycle(db)
        logger.info("Reminder worker cycle completed: %s", stats)
        return stats
    except Exception:
        db.rollback()
        logger.exception("Error during reminder worker cycle")
        raise
    finally:
        db.close()


def main() -> None:
    settings = get_settings()
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        run_once,
        trigger="interval",
        seconds=settings.WORKER_POLL_SECONDS,
        id="medipal_reminder_cycle",
        max_instances=1,
        coalesce=True,
    )

    def _shutdown(signum, _frame):
        logger.info("Received signal %s; shutting down MediPal reminder worker...", signum)
        scheduler.shutdown(wait=False)
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    logger.info(
        "Starting MediPal reminder worker (poll=%ss, grace=%sm)...",
        settings.WORKER_POLL_SECONDS,
        settings.REMINDER_GRACE_MINUTES,
    )
    # Run immediately on startup so restarts catch up right away
    try:
        run_once()
    except Exception:
        pass
    scheduler.start()


if __name__ == "__main__":
    main()
