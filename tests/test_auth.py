from datetime import datetime, timedelta, timezone

from src.db import get_db_connection, write_transaction
from src.models.password_reset_token import PasswordResetToken


def test_valid_student_registration_instant_activation(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "studentID": "202401725",
            "fullName": "Omar Ashraf",
            "email": "s-omar-reg@zewailcity.edu.eg",
            "password": "StrongPass!2026",
        },
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["user"]["isVerified"] is True
    assert data["user"]["role"] == "STUDENT"
    assert data["student"]["studentID"] == "202401725"

    me_resp = client.get("/api/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["student"]["studentID"] == "202401725"


def test_reject_non_institutional_email_and_duplicate_id(client):
    bad_email_resp = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400726",
            "fullName": "Test Student",
            "email": "student@gmail.com",
            "password": "StrongPass!2026",
        },
    )
    assert bad_email_resp.status_code == 400
    assert "email" in bad_email_resp.get_json()["errors"]

    first = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400727",
            "fullName": "First Student",
            "email": "s-first@zewailcity.edu.eg",
            "password": "StrongPass!2026",
        },
    )
    assert first.status_code == 201

    dup = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400727",
            "fullName": "Duplicate Student",
            "email": "s-second@zewailcity.edu.eg",
            "password": "StrongPass!2026",
        },
    )
    assert dup.status_code == 409


def test_password_complexity_enforcement(client):
    weak = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400728",
            "fullName": "Weak Pass",
            "email": "s-weak@zewailcity.edu.eg",
            "password": "weak",
        },
    )
    assert weak.status_code == 400

    valid = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400728",
            "fullName": "Strong Pass",
            "email": "s-strong@zewailcity.edu.eg",
            "password": "ValidPass#2026",
        },
    )
    assert valid.status_code == 201

    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT passwordHash FROM User WHERE email = ?",
            ("s-strong@zewailcity.edu.eg",),
        ).fetchone()
        assert row is not None
        assert row["passwordHash"].startswith("$argon2id$")
    finally:
        conn.close()


def test_login_success_resets_failed_attempts(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400729",
            "fullName": "Login Reset",
            "email": "s-loginreset@zewailcity.edu.eg",
            "password": "ValidPass#2026",
        },
    )
    assert reg.status_code == 201
    client.post("/api/auth/logout")

    for _ in range(2):
        fail = client.post(
            "/api/auth/login",
            json={"email": "s-loginreset@zewailcity.edu.eg", "password": "WrongPassword1!"},
        )
        assert fail.status_code == 401

    ok = client.post(
        "/api/auth/login",
        json={"email": "s-loginreset@zewailcity.edu.eg", "password": "ValidPass#2026"},
    )
    assert ok.status_code == 200

    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT failedAttempts, lockedUntil FROM User WHERE email = ?",
            ("s-loginreset@zewailcity.edu.eg",),
        ).fetchone()
        assert row["failedAttempts"] == 0
        assert row["lockedUntil"] is None
    finally:
        conn.close()


def test_five_failed_logins_lock_account_15_minutes_and_audit_log(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400730",
            "fullName": "Lockout Target",
            "email": "s-lockout@zewailcity.edu.eg",
            "password": "ValidPass#2026",
        },
    )
    assert reg.status_code == 201
    user_id = reg.get_json()["user"]["userID"]
    client.post("/api/auth/logout")

    for _ in range(5):
        resp = client.post(
            "/api/auth/login",
            json={"email": "s-lockout@zewailcity.edu.eg", "password": "WrongPassword1!"},
        )
        assert resp.status_code == 401

    locked_resp = client.post(
        "/api/auth/login",
        json={"email": "s-lockout@zewailcity.edu.eg", "password": "ValidPass#2026"},
    )
    assert locked_resp.status_code == 423
    assert locked_resp.get_json()["retryAfterSeconds"] > 0

    conn = get_db_connection()
    try:
        audit = conn.execute(
            "SELECT actionType FROM AuditLog WHERE user_id = ? AND actionType = 'LOCKOUT'",
            (user_id,),
        ).fetchone()
        assert audit is not None
    finally:
        conn.close()


def test_single_use_password_reset_token_and_expiry(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "studentID": "202400731",
            "fullName": "Reset User",
            "email": "s-reset@zewailcity.edu.eg",
            "password": "OldPassword!1",
        },
    )
    assert reg.status_code == 201
    user_id = reg.get_json()["user"]["userID"]
    client.post("/api/auth/logout")

    raw_token = PasswordResetToken.create(user_id)
    reset_resp = client.post(
        "/api/auth/reset-password",
        json={"token": raw_token, "newPassword": "NewPassword!2"},
    )
    assert reset_resp.status_code == 200

    reuse_resp = client.post(
        "/api/auth/reset-password",
        json={"token": raw_token, "newPassword": "AnotherPass!3"},
    )
    assert reuse_resp.status_code == 400

    login_new = client.post(
        "/api/auth/login",
        json={"email": "s-reset@zewailcity.edu.eg", "password": "NewPassword!2"},
    )
    assert login_new.status_code == 200

    expired_token = PasswordResetToken.create(user_id)
    past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    with write_transaction() as conn:
        conn.execute(
            "UPDATE PasswordResetToken SET expiresAt = ? WHERE user_id = ? AND isUsed = 0",
            (past, user_id),
        )

    expired_resp = client.post(
        "/api/auth/reset-password",
        json={"token": expired_token, "newPassword": "ExpiredTest!4"},
    )
    assert expired_resp.status_code == 400
