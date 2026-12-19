"""Bonus 1B: Lazy Flask extension registry for the Application Factory pattern."""

import os
from typing import Any

from flask import Flask
from flask_cors import CORS

from src.patterns.db_manager import DatabaseManager
from src.patterns.notification_adapter import build_notification_adapter

# Unbound extension instance initialized per app inside create_app().
cors = CORS()


def init_extensions(app: Flask, config_name: str = "development") -> dict[str, Any]:
    """Bind extensions cleanly to the given Flask app with zero global state."""
    cors.init_app(
        app,
        origins=[app.config["FRONTEND_ORIGIN"]],
        supports_credentials=True,
    )

    state: dict[str, Any] = {
        "config_name": config_name,
        "cors": cors,
        "scheduler": None,
        "db_manager": DatabaseManager.get_instance(),
        "notification_adapter": build_notification_adapter(app.config),
    }
    app.extensions["zewail_pulse"] = state
    return state


def init_scheduler_extension(app: Flask) -> Any:
    """Start the background scheduler outside tests and record it on app.extensions."""
    if app.config.get("TESTING") or os.getenv("PYTEST_CURRENT_TEST"):
        return None

    scheduler_instance = None
    try:
        from src.services import scheduler as scheduler_service

        starter = getattr(scheduler_service, "start_scheduler", None) or getattr(
            scheduler_service, "init_scheduler", None
        )
        if callable(starter):
            scheduler_instance = starter(app)
    except ImportError:
        scheduler_instance = None

    state = app.extensions.setdefault("zewail_pulse", {})
    state["scheduler"] = scheduler_instance
    return scheduler_instance
