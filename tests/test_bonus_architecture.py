"""Bonus 1A tests verifying project-wide Flask Blueprint modularization (system_bp)."""

import os

from src.app import create_app
from src.config import TestingConfig


def test_all_eleven_domain_blueprints_registered_and_no_inline_app_routes(tmp_path):
    class IsolatedConfig(TestingConfig):
        DATABASE_PATH = str(tmp_path / "bp_test.db")
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    app = create_app(IsolatedConfig)

    expected_blueprints = {
        "auth",
        "students",
        "events",
        "clubs",
        "memberships",
        "content",
        "budget",
        "proposals",
        "charters",
        "admin",
        "system",
    }
    assert expected_blueprints.issubset(set(app.blueprints.keys()))

    # Every non-static route must belong to a named Blueprint (zero inline @app.route rules).
    inline_endpoints = [
        rule.endpoint
        for rule in app.url_map.iter_rules()
        if "." not in rule.endpoint and rule.endpoint != "static"
    ]
    assert inline_endpoints == []

    # Verify extracted system_bp endpoints live under "system.*"
    system_endpoints = {
        rule.rule: rule.endpoint
        for rule in app.url_map.iter_rules()
        if rule.endpoint.startswith("system.")
    }
    assert system_endpoints == {
        "/api/health": "system.health_check",
        "/uploads/<path:filename>": "system.serve_upload",
        "/favicon.ico": "system.serve_favicon",
        "/": "system.serve_index",
    }


def test_system_blueprint_routes_serve_expected_responses(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok", "database": "connected"}

    index = client.get("/")
    assert index.status_code == 200

    favicon = client.get("/favicon.ico")
    assert favicon.status_code in (200, 204)

    upload_dir = client.application.config["UPLOAD_FOLDER"]
    sample_path = os.path.join(upload_dir, "avatars", "sample.txt")
    with open(sample_path, "w", encoding="utf-8") as fh:
        fh.write("hello")

    uploaded = client.get("/uploads/avatars/sample.txt")
    assert uploaded.status_code == 200
    assert uploaded.data == b"hello"
