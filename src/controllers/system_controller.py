"""SystemController — Bonus 1A: Modular System Blueprint (/api/health, /uploads, /favicon.ico, /)."""

import os
import sys

from flask import Blueprint, current_app, jsonify, send_from_directory

from src.db import DatabaseError, get_db_connection

_DEFAULT_GET_DB_CONNECTION = get_db_connection

system_bp = Blueprint("system", __name__)


def _views_directory() -> str:
    """Resolve the active static views directory for SPA and asset serving."""
    if current_app.static_folder:
        return current_app.static_folder
    return os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "views",
    )


def _resolve_db_connector():
    """Honor monkeypatches on either system_controller or src.app without circular imports."""
    if get_db_connection is not _DEFAULT_GET_DB_CONNECTION:
        return get_db_connection
    app_module = sys.modules.get("src.app")
    app_connector = getattr(app_module, "get_db_connection", None)
    if app_connector is not None and app_connector is not _DEFAULT_GET_DB_CONNECTION:
        return app_connector
    return get_db_connection


@system_bp.route("/api/health", methods=["GET"])
def health_check():
    """Verify application and SQLite database connectivity."""
    try:
        connector = _resolve_db_connector()
        conn = connector()
        try:
            conn.execute("SELECT 1;").fetchone()
        finally:
            conn.close()
        return jsonify({"status": "ok", "database": "connected"}), 200
    except DatabaseError:
        return jsonify({"status": "error", "database": "unavailable"}), 503


@system_bp.route("/uploads/<path:filename>", methods=["GET"])
def serve_upload(filename: str):
    """Serve uploaded files safely from UPLOAD_FOLDER."""
    return send_from_directory(
        os.path.abspath(current_app.config["UPLOAD_FOLDER"]),
        filename,
    )


@system_bp.route("/favicon.ico", methods=["GET"])
def serve_favicon():
    """Serve the site logo as favicon to prevent browser 404 errors."""
    logo_dir = os.path.join(_views_directory(), "assets", "images")
    logo_file = "zewail-pulse-logo.png"
    if os.path.exists(os.path.join(logo_dir, logo_file)):
        return send_from_directory(logo_dir, logo_file, mimetype="image/png")
    return "", 204


@system_bp.route("/", methods=["GET"])
def serve_index():
    """Serve the frontend SPA entry page if present."""
    views_dir = _views_directory()
    index_path = os.path.join(views_dir, "index.html")
    if os.path.exists(index_path):
        return send_from_directory(views_dir, "index.html")
    return jsonify({"service": "Zewail Pulse API", "status": "running"}), 200
