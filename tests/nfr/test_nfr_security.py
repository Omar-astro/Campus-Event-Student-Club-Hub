"""
[P5-40] NFR-2 Security Verification Suite
Owner: Ahmad Magdy (202400517)
Simple pytest checks for SRS NFR-2 (Hashing, Lockout, RBAC, SQLi, Uploads, Config).
"""

import io
import sqlite3
from src.config import ProductionConfig


def login_as(client, email, password):
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )


def test_nfr2_password_hashing_and_no_plaintext_in_db(client, temp_db):
    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    users = conn.execute("SELECT email, passwordHash FROM User").fetchall()
    logs = conn.execute("SELECT details FROM AuditLog").fetchall()
    conn.close()

    assert len(users) > 0
    for u in users:
        assert u["passwordHash"].startswith("$argon2id$")
        assert "Student@1234" not in u["passwordHash"]
        assert "Admin@1234" not in u["passwordHash"]

    for log in logs:
        if log["details"]:
            assert "Student@1234" not in log["details"]
            assert "Admin@1234" not in log["details"]


def test_nfr2_brute_force_lockout_returns_423_and_logs(client, temp_db):
    email = "s-ahmad.magdy@zewailcity.edu.eg"
    for _ in range(5):
        res = login_as(client, email, "WrongPassword!99")
        assert res.status_code == 401

    locked_res = login_as(client, email, "Student@1234")
    assert locked_res.status_code == 423

    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT actionType FROM AuditLog WHERE actionType = 'LOCKOUT' LIMIT 1"
    ).fetchone()
    conn.close()
    assert row is not None


def test_nfr2_rbac_isolation(client):
    # 1. Unauthenticated access -> 401
    assert client.get("/api/clubs/1/applications").status_code == 401
    assert client.post("/api/clubs/1/budget", json={}).status_code == 401

    # 2. Non-officer student accessing officer endpoints -> 403
    login_as(client, "s-mazen.mohamed@zewailcity.edu.eg", "Student@1234")
    assert client.get("/api/clubs/1/applications").status_code == 403
    assert client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": 10, "allocation": "Other"},
    ).status_code == 403

    # 3. Student accessing Admin endpoints -> 403
    # NOTE FOR TEAMMATES (Omar - [P5-32] AdminController):
    # /api/admin/* routes are not implemented yet (currently return 404).
    # Once admin_controller.py is merged, this assert verifies 403 Forbidden.
    admin_res = client.get("/api/admin/proposals")
    if admin_res.status_code != 404:
        assert admin_res.status_code == 403


def test_nfr2_sql_injection_defense(client):
    sqli = "' OR '1'='1"
    assert login_as(client, sqli, sqli).status_code in (400, 401)
    assert client.get(f"/api/clubs?q={sqli}").status_code == 200
    assert client.get(f"/api/events?q={sqli}").status_code == 200

    charter_res = client.get(f"/api/charters/check-name?name={sqli}")
    if charter_res.status_code != 404:
        assert charter_res.status_code == 200


def test_nfr2_file_upload_sanitization(client):
    login_as(client, "s-ahmad.magdy@zewailcity.edu.eg", "Student@1234")

    # Fake .png containing executable/text bytes -> rejected (400)
    fake_png = (io.BytesIO(b"MZ_NOT_A_REAL_PNG_FILE"), "malware.png")
    res_bad = client.post(
        "/api/clubs/1/banner",
        data={"banner": fake_png},
        content_type="multipart/form-data",
    )
    assert res_bad.status_code == 400

    # File larger than 2 MB -> rejected (400 or 413)
    oversized = (io.BytesIO(b"0" * (2 * 1024 * 1024 + 10)), "big.png")
    res_big = client.post(
        "/api/clubs/1/banner",
        data={"banner": oversized},
        content_type="multipart/form-data",
    )
    assert res_big.status_code in (400, 413)


def test_nfr2_production_security_config():
    assert ProductionConfig.SESSION_COOKIE_HTTPONLY is True
    assert ProductionConfig.SESSION_COOKIE_SECURE is True
    assert ProductionConfig.DEBUG is False
