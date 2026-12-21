from collections.abc import Mapping
import html
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from src.config import build_isolated_testing_config, get_config
import src.controllers as controllers
from src.db import DatabaseError, get_db_connection, init_db
from src.extensions import init_extensions, init_scheduler_extension


def _ensure_upload_directories(upload_folder: str) -> None:
    os.makedirs(upload_folder, exist_ok=True)
    for subdir in ("avatars", "banners", "posters"):
        os.makedirs(os.path.join(upload_folder, subdir), exist_ok=True)


def _ensure_database_initialized(app: Flask) -> None:
    """Initialize schema and seed data on first run if the SQLite database has no tables."""
    testing_mode = bool(app.config.get("TESTING") or os.getenv("PYTEST_CURRENT_TEST"))
    if testing_mode and not app.config.get("AUTO_INIT_TEST_DB"):
        return

    db_path = app.config.get("DATABASE_PATH")
    conn = get_db_connection(db_path)
    try:
        has_student_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'Student';"
        ).fetchone()
    finally:
        conn.close()

    if has_student_table is None:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        schema_path = os.path.join(project_root, "deployment", "schema.sql")
        seed_path = os.path.join(project_root, "deployment", "seed.sql")
        init_db(db_path=db_path, schema_path=schema_path, seed_path=seed_path)
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        evolution_path = os.path.join(project_root, "deployment", "schema_v2_evolution.sql")
        if os.path.exists(evolution_path):
            init_db(db_path=db_path, schema_path=evolution_path)


def _register_error_handlers(app: Flask) -> None:
    
    def _wants_json() -> bool:
        if request.path.startswith("/api/"):
            return True
        return (
            request.accept_mimetypes["application/json"]
            > request.accept_mimetypes["text/html"]
        )

    def _error_response(message: str, status_code: int):
        if _wants_json():
            return jsonify({"error": message}), status_code
        safe_msg = html.escape(message)
        page = (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>Error {status_code} — Zewail Pulse</title></head>"
            "<body style='font-family:system-ui,sans-serif;max-width:560px;margin:4rem auto;padding:1.5rem;'>"
            f"<h1>Error {status_code}</h1><p>{safe_msg}</p>"
            "<p><a href='/'>Return to Zewail Pulse</a></p></body></html>"
        )
        return page, status_code, {"Content-Type": "text/html; charset=utf-8"}

    @app.errorhandler(DatabaseError)
    def handle_database_error(_err: DatabaseError):
        return _error_response("A database error occurred. Please try again.", 500)

    @app.errorhandler(413)
    def handle_payload_too_large(_err):
        return _error_response("Uploaded file exceeds the maximum allowed size.", 413)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return _error_response(err.description or err.name, err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(_err: Exception):
        return _error_response("An unexpected internal error occurred.", 500)


def _resolve_config(config_name=None):
    """Resolve configuration from name ('development'|'testing'|'production'), class, or dict."""
    if config_name is None:
        resolved_name = (os.getenv("FLASK_ENV") or "development").strip().lower()
        cfg = get_config(resolved_name)
        if resolved_name == "testing":
            return build_isolated_testing_config(), "testing", None
        return cfg, resolved_name, None

    if isinstance(config_name, str):
        resolved_name = config_name.strip().lower()
        cfg = get_config(resolved_name)
        if resolved_name == "testing":
            return build_isolated_testing_config(), "testing", None
        return cfg, resolved_name, None

    if isinstance(config_name, Mapping):
        base_name = (os.getenv("FLASK_ENV") or "development").strip().lower()
        return get_config(base_name), "custom", dict(config_name)

    inferred_name = "testing" if getattr(config_name, "TESTING", False) else "custom"
    return config_name, inferred_name, None


def create_app(config_name=None) -> Flask:
    """Application Factory creating an isolated Flask app for development, testing, or production."""
    views_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "views")

    app = Flask(
        __name__,
        static_folder=views_dir,
        static_url_path="",
    )
    cfg, resolved_name, mapping_overrides = _resolve_config(config_name)
    app.config.from_object(cfg)
    if mapping_overrides:
        app.config.from_mapping(mapping_overrides)
    app.config["CONFIG_NAME"] = resolved_name

    init_extensions(app, config_name=resolved_name)

    _ensure_upload_directories(app.config["UPLOAD_FOLDER"])
    _ensure_database_initialized(app)

    if hasattr(controllers, "register_blueprints"):
        controllers.register_blueprints(app)

    _register_error_handlers(app)
    init_scheduler_extension(app)
    return app


if __name__ == "__main__":
    application = create_app()
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    application.run(
        host=host,
        port=port,
        debug=application.config.get("DEBUG", False),
    )
