"""Bonus 1A, 1B, 1C & 1D tests: Blueprints, App Factory, Repositories & Design Patterns."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
import sqlite3
import pytest

from src.app import create_app
from src.config import DevelopmentConfig, ProductionConfig, TestingConfig, get_config
from src.extensions import cors
from src.patterns import (
    DatabaseManager,
    MockNotificationAdapter,
    NotificationAdapter,
    SMTPNotificationAdapter,
    build_notification_adapter,
)
from src.repositories import (
    AuditLogRepository,
    BaseRepository,
    ConflictError,
    InvariantViolationError,
    NotFoundError,
    PasswordResetTokenRepository,
    StudentRepository,
    UserRepository,
    WebsiteAdminRepository,
)
from src.services.email_service import EmailService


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


def test_get_config_selects_known_environments_and_rejects_unknown():
    assert get_config("development") is DevelopmentConfig
    assert get_config("testing") is TestingConfig
    assert get_config("production") is ProductionConfig

    with pytest.raises(ValueError):
        get_config("staging")

    with pytest.raises(ValueError):
        get_config("")

    with pytest.raises(ValueError):
        create_app("invalid-env")


def test_create_app_supports_named_configs_and_extensions_registry():
    test_app = create_app("testing")
    prod_app = create_app("production")

    assert test_app.config["CONFIG_NAME"] == "testing"
    assert test_app.config["TESTING"] is True
    assert test_app.config["SESSION_COOKIE_SECURE"] is False

    assert prod_app.config["CONFIG_NAME"] == "production"
    assert prod_app.config["DEBUG"] is False
    assert prod_app.config["TESTING"] is False
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True

    assert test_app.extensions["zewail_pulse"]["config_name"] == "testing"
    assert test_app.extensions["zewail_pulse"]["cors"] is cors
    assert prod_app.extensions["zewail_pulse"]["config_name"] == "production"


def test_multiple_testing_app_instances_are_completely_isolated():
    app_one = create_app("testing")
    app_two = create_app("testing")

    assert app_one is not app_two
    assert app_one.config["DATABASE_PATH"] != app_two.config["DATABASE_PATH"]
    assert app_one.config["UPLOAD_FOLDER"] != app_two.config["UPLOAD_FOLDER"]

    client_one = app_one.test_client()
    client_two = app_two.test_client()

    assert client_one.get("/api/health").status_code == 200
    assert client_two.get("/api/health").status_code == 200

    res = client_one.post(
        "/api/auth/register",
        json={
            "studentID": "202409999",
            "fullName": "Isolated User",
            "email": "isolated_factory_test@zewailcity.edu.eg",
            "password": "Password123!",
        },
    )
    assert res.status_code == 201

    # Verify app_one write did NOT pollute app_two's SQLite database.
    login_in_two = client_two.post(
        "/api/auth/login",
        json={
            "email": "isolated_factory_test@zewailcity.edu.eg",
            "password": "Password123!",
        },
    )
    assert login_in_two.status_code == 401


def test_base_repository_is_abstract_and_supports_injected_db_manager():
    with pytest.raises(TypeError):
        BaseRepository()

    class _MockDbManager:
        def __init__(self):
            self.conn = sqlite3.connect(":memory:")
            self.conn.row_factory = sqlite3.Row
            self.conn.execute(
                "CREATE TABLE Demo (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)"
            )
            self.conn.commit()

        def get_connection(self):
            return sqlite3.connect(":memory:")

        @contextmanager
        def write_transaction(self):
            self.conn.execute("BEGIN IMMEDIATE;")
            try:
                yield self.conn
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise

    class _DemoRepo(BaseRepository):
        @property
        def table_name(self) -> str:
            return "Demo"

    manager = _MockDbManager()
    repo = _DemoRepo(db_manager=manager)
    inserted_id = repo.execute("INSERT INTO Demo (name) VALUES (?)", ("alpha",))
    row = repo.fetch_one("SELECT * FROM Demo WHERE id = ?", (inserted_id,), conn=manager.conn)
    assert row == {"id": 1, "name": "alpha"}
    manager.conn.close()


def test_identity_repositories_roundtrip_and_invariants(tmp_path):
    from src.db import init_db

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    schema_path = os.path.join(project_root, "deployment", "schema.sql")
    seed_path = os.path.join(project_root, "deployment", "seed.sql")

    db_path = str(tmp_path / "repo_test.db")
    init_db(db_path, schema_path, seed_path)

    class _PathDbManager:
        def __init__(self, path):
            self.path = path

        def get_connection(self):
            from src.db import get_db_connection

            return get_db_connection(self.path)

        @contextmanager
        def write_transaction(self):
            from src.db import write_transaction

            with write_transaction(self.path) as conn:
                yield conn

    db_mgr = _PathDbManager(db_path)
    user_repo = UserRepository(db_manager=db_mgr)
    student_repo = StudentRepository(db_manager=db_mgr)
    admin_repo = WebsiteAdminRepository(db_manager=db_mgr)
    token_repo = PasswordResetTokenRepository(db_manager=db_mgr)
    audit_repo = AuditLogRepository(db_manager=db_mgr)

    created_user = user_repo.create_student_with_user(
        email="repo_student@zewailcity.edu.eg",
        password_hash="hashed_pw",
        student_id="202488888",
        full_name="Repo Student",
    )
    assert created_user["email"] == "repo_student@zewailcity.edu.eg"
    assert student_repo.get_by_student_id("202488888")["fullName"] == "Repo Student"

    with pytest.raises(ConflictError):
        user_repo.create_student_with_user(
            email="repo_student@zewailcity.edu.eg",
            password_hash="hashed_pw",
            student_id="202488889",
            full_name="Duplicate Email",
        )

    token_repo.create_token(created_user["userID"], "hash_abc", "2099-01-01T00:00:00+00:00")
    assert token_repo.find_valid_by_hash("hash_abc") is not None
    token_repo.mark_used(None, created_user["userID"])
    assert token_repo.find_valid_by_hash("hash_abc") is None
    assert token_repo.purge_expired() >= 1

    admins = admin_repo.list_all()
    assert len(admins) >= 1
    first_admin = admins[0]
    if admin_repo.count_active() == 1:
        with pytest.raises(InvariantViolationError):
            admin_repo.deactivate_admin(first_admin["adminID"], first_admin["userID"])

    with pytest.raises(NotFoundError):
        admin_repo.deactivate_admin(999999, first_admin["userID"])

    audit_repo.insert_entry(created_user["userID"], "PASSWORD_RESET", "User:repo_test", "ok")
    recent = audit_repo.list_recent(limit=5, action_type="PASSWORD_RESET")
    assert any(entry["targetEntity"] == "User:repo_test" for entry in recent)


def test_identity_models_contain_no_direct_db_or_sqlite_imports():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    identity_models = (
        "user.py",
        "student.py",
        "website_admin.py",
        "password_reset_token.py",
        "audit_log.py",
    )
    for filename in identity_models:
        path = os.path.join(project_root, "src", "models", filename)
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        assert "get_db_connection" not in source
        assert "write_transaction" not in source
        assert "sqlite3" not in source


def test_database_manager_thread_safe_singleton_and_transactions(tmp_path):
    DatabaseManager.reset_instance()
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            instances = list(pool.map(lambda _: DatabaseManager.get_instance(), range(16)))

        first = DatabaseManager()
        assert all(inst is first for inst in instances)

        db_path = str(tmp_path / "singleton.db")
        first.configure(db_path, timeout=5.0)
        conn = first.get_connection()
        try:
            fk = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
            assert fk == 1
        finally:
            conn.close()

        with first.write_transaction() as tx:
            tx.execute("CREATE TABLE Sample (id INTEGER PRIMARY KEY, val TEXT)")
            tx.execute("INSERT INTO Sample (val) VALUES ('committed')")

        with pytest.raises(RuntimeError):
            with first.write_transaction() as tx:
                tx.execute("INSERT INTO Sample (val) VALUES ('rolled_back')")
                raise RuntimeError("boom")

        check_conn = first.get_connection()
        try:
            rows = [r["val"] for r in check_conn.execute("SELECT val FROM Sample").fetchall()]
            assert rows == ["committed"]
        finally:
            check_conn.close()
    finally:
        DatabaseManager.reset_instance()


def test_notification_adapter_pattern_and_app_extension_wiring():
    with pytest.raises(TypeError):
        NotificationAdapter()

    mock_adapter = MockNotificationAdapter()
    EmailService.set_adapter(mock_adapter)
    try:
        res = EmailService.send_email("student@zewailcity.edu.eg", "Subject", "Body")
        assert res["status"] == "mocked"
        assert len(mock_adapter.outbox) == 1
        assert mock_adapter.outbox[0]["to"] == "student@zewailcity.edu.eg"
    finally:
        EmailService.set_adapter(None)

    smtp_adapter = build_notification_adapter(
        {
            "TESTING": False,
            "SMTP_HOST": "smtp.example.org",
            "SMTP_PORT": 587,
            "SMTP_USE_TLS": True,
            "SMTP_USER": "noreply@zewailcity.edu.eg",
            "SMTP_PASSWORD": "secret",
        }
    )
    assert isinstance(smtp_adapter, SMTPNotificationAdapter)

    test_app = create_app("testing")
    ext_state = test_app.extensions["zewail_pulse"]
    assert ext_state["db_manager"] is DatabaseManager.get_instance()
    assert isinstance(ext_state["notification_adapter"], MockNotificationAdapter)



