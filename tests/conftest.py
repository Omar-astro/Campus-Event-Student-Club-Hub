# ============================================================================
# Zewail Pulse — Pytest Fixtures Template
# Reference: SDD Section 3.3 & Phase 4 Verification
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-39] Isolated SQLite Test Database, Flask Test Client & Auth Helpers
# What needs to be built here:
# - Fixture temp_db(tmp_path): create fresh SQLite DB initialized with deployment/schema.sql
#   and deployment/seed.sql per test function.
# - Fixture client(temp_db): configure Flask TestingConfig pointing to temp_db and temp UPLOAD_FOLDER,
#   mock EmailService dispatchers to capture sent emails without live SMTP, and yield app.test_client().
# - Helper login_as(client, email, password): convenience helper for authenticated test sessions.

import os
import pytest

from src.app import create_app
from src.config import TestingConfig
from src.db import init_db
import src.services.email_service as email_service


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEMA_PATH = os.path.join(PROJECT_ROOT, "deployment", "schema.sql")
SEED_PATH = os.path.join(PROJECT_ROOT, "deployment", "seed.sql")


@pytest.fixture
def temp_db(tmp_path):
    db_path = str(tmp_path / "test_zewail_pulse.db")
    init_db(db_path, SCHEMA_PATH, SEED_PATH)
    return db_path


@pytest.fixture
def client(temp_db, tmp_path, monkeypatch):
    sent_emails = []

    def fake_send(*args, **kwargs):
        sent_emails.append({"args": args, "kwargs": kwargs})
        return True

    if hasattr(email_service, "EmailService"):
        for method_name in ("send_email", "send_password_reset", "send_event_reminder"):
            if hasattr(email_service.EmailService, method_name):
                monkeypatch.setattr(
                    email_service.EmailService,
                    method_name,
                    staticmethod(fake_send),
                )

    for fn_name in ("send_email", "send_password_reset", "send_event_reminder"):
        if hasattr(email_service, fn_name):
            monkeypatch.setattr(email_service, fn_name, fake_send)

    class IsolatedTestConfig(TestingConfig):
        DATABASE_PATH = temp_db
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    app = create_app(IsolatedTestConfig)
    app.sent_emails = sent_emails

    with app.test_client() as test_client:
        yield test_client


def login_as(client, email, password):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )

