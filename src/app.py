import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from src.config import get_config
import src.controllers as controllers
from src.db import DatabaseError, get_db_connection, init_db


def _ensure_upload_directories(upload_folder: str) -> None:
    os.makedirs(upload_folder, exist_ok=True)
    os.makedirs(os.path.join(upload_folder, "avatars"), exist_ok=True)


def _ensure_database_initialized(app: Flask) -> None:
    """Initialize schema and seed data on first run if the SQLite database has no tables."""
    if app.config.get("TESTING") or os.getenv("PYTEST_CURRENT_TEST"):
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


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(DatabaseError)
    def handle_database_error(_err: DatabaseError):
        return jsonify({"error": "A database error occurred. Please try again."}), 500

    @app.errorhandler(413)
    def handle_payload_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds the maximum allowed size."}), 413

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.description or err.name}), err.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(_err: Exception):
        return jsonify({"error": "An unexpected internal error occurred."}), 500


def _start_scheduler_if_enabled(app: Flask) -> None:
    if app.config.get("TESTING") or os.getenv("PYTEST_CURRENT_TEST"):
        return

    try:
        from src.services import scheduler as scheduler_service

        if hasattr(scheduler_service, "start_scheduler"):
            scheduler_service.start_scheduler(app)
    except ImportError:
        pass


def create_app(config_class=None) -> Flask:
    views_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "views")

    app = Flask(
        __name__,
        static_folder=views_dir,
        static_url_path="",
    )
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    CORS(
        app,
        origins=[app.config["FRONTEND_ORIGIN"]],
        supports_credentials=True,
    )

    _ensure_upload_directories(app.config["UPLOAD_FOLDER"])
    _ensure_database_initialized(app)

    if hasattr(controllers, "register_blueprints"):
        controllers.register_blueprints(app)

    _register_error_handlers(app)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Verify application and SQLite database connectivity."""
        try:
            conn = get_db_connection()
            try:
                conn.execute("SELECT 1;").fetchone()
            finally:
                conn.close()
            return jsonify({"status": "ok", "database": "connected"}), 200
        except DatabaseError:
            return jsonify({"status": "error", "database": "unavailable"}), 503

    @app.route("/uploads/<path:filename>", methods=["GET"])
    def serve_upload(filename: str):
        """Serve uploaded files safely from UPLOAD_FOLDER."""
        return send_from_directory(
            os.path.abspath(app.config["UPLOAD_FOLDER"]),
            filename,
        )

    @app.route("/", methods=["GET"])
    def serve_index():
        """Serve the frontend SPA entry page if present."""
        index_path = os.path.join(views_dir, "index.html")
        if os.path.exists(index_path):
            return send_from_directory(views_dir, "index.html")
        return jsonify({"service": "Zewail Pulse API", "status": "running"}), 200

    _start_scheduler_if_enabled(app)
    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=application.config.get("DEBUG", False))

# =========================================================================
# [P5-03] Phase 5 App Core Updates (Omar Ashraf — feature/p5-admin-governance-devops)
# What needs to be updated here:
# 1. Create /uploads/banners (and /uploads/posters) in _ensure_upload_directories() for FR-15.
# 2. Ensure NFR-4 styled error response for HTML requests vs JSON API requests (0 stack traces).
# 3. Support HOST/PORT env vars & Gunicorn WSGI entrypoint (`src.app:create_app()`).
#
# [B1A-01 / B1B-01] BONUS 1A & 1B Slot (Dedicated Branch: bonus/blueprints-app-factory):
# 1. Refactor create_app(config_name=None) to accept string env names
#    ("development", "testing", "production") cleanly via get_config(config_name).
# 2. Move /api/health, /uploads/<filename>, and / static routes into a dedicated
#    system_bp Blueprint so app.py contains zero inline route handlers (Bonus 1A).
# 3. Initialize CORS, DatabaseManager, NotificationAdapter, and APScheduler lazily
#    via src/extensions.py with zero global mutable state (Bonus 1B).
# =========================================================================


