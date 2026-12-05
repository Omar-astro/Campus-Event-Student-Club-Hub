import atexit
import os
from typing import Any, Optional
from apscheduler.schedulers.background import BackgroundScheduler

_scheduler: Optional[BackgroundScheduler] = None

def _run_due_reminders(app: Any) -> None:
    from src.controllers.event_controller import sendDueReminders

    with app.app_context():
        sendDueReminders()

def _cleanup_expired_reset_tokens(app: Any) -> None:
    with app.app_context():
        try:
            from src.models.password_reset_token import PasswordResetToken

            cleanup_fn = getattr(PasswordResetToken, "deleteExpired", None)
            if callable(cleanup_fn):
                cleanup_fn()
        except Exception:
            pass

def init_scheduler(app: Any) -> Optional[BackgroundScheduler]:
    global _scheduler

    if app.config.get("TESTING") or os.environ.get("PYTEST_CURRENT_TEST"):
        return None

    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return None

    if _scheduler is not None and _scheduler.running:
        return _scheduler

    interval_seconds = int(app.config.get("SCHEDULER_INTERVAL_SECONDS", 60))
    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(
        func=_run_due_reminders,
        args=[app],
        trigger="interval",
        seconds=interval_seconds,
        id="event_24h_reminders",
        replace_existing=True,
    )
    scheduler.add_job(
        func=_cleanup_expired_reset_tokens,
        args=[app],
        trigger="interval",
        minutes=15,
        id="expired_reset_token_cleanup",
        replace_existing=True,
    )
    scheduler.start()
    _scheduler = scheduler
    atexit.register(shutdown_scheduler)
    return _scheduler

def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None