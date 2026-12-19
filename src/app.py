import html
import os

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from src.config import get_config
import src.controllers as controllers
from src.db import DatabaseError, get_db_connection, init_db


def _ensure_upload_directories(upload_folder: str) -> None:
    os.makedirs(upload_folder, exist_ok=True)
    for subdir in ("avatars", "banners", "posters"):
        os.makedirs(os.path.join(upload_folder, subdir), exist_ok=True)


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

    @app.route("/favicon.ico", methods=["GET"])
    def serve_favicon():
        """Serve the site logo as favicon to prevent browser 404 errors."""
        logo_dir = os.path.join(views_dir, "assets", "images")
        logo_file = "zewail-pulse-logo.png"
        if os.path.exists(os.path.join(logo_dir, logo_file)):
            return send_from_directory(logo_dir, logo_file, mimetype="image/png")
        return "", 204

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
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "5000"))
    application.run(
        host=host,
        port=port,
        debug=application.config.get("DEBUG", False),
    )

# =========================================================================
# [B1A-01 / B1B-01] BONUS 1A & 1B Slot (Dedicated Branch: bonus/blueprints-app-factory):
# =========================================================================


