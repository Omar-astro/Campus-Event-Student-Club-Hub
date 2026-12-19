"""
=========================================================================
[B3-01] BONUS 3 (+1.0 Grade): Flask app.test_client() E2E Integration Suite
- Omar Ashraf: Auth/Reset/Profile, Admin Governance, Error Handlers &
  Bonus 1A–1D / FR-25 Full-Stack E2E Integration Journeys implemented below.
- Teammate E2E Slots (Event/Proposal/Charter & Club/Content/Budget) preserved below.
=========================================================================
"""

import io
from PIL import Image

from src.app import create_app
from src.patterns import DatabaseManager, MockNotificationAdapter


def _make_png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(11, 37, 69)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def test_e2e_auth_reset_profile_recommendations_and_admin_governance():
    """End-to-end journey using real create_app('testing') + MockNotificationAdapter."""
    app = create_app("testing")
    adapter = app.extensions["zewail_pulse"]["notification_adapter"]
    assert isinstance(adapter, MockNotificationAdapter)
    assert app.extensions["zewail_pulse"]["db_manager"] is DatabaseManager.get_instance()

    with app.test_client() as client:
        # 1. Unauthenticated access rejected cleanly
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/admin/proposals").status_code == 401

        # 2. Register new student -> verify /me -> update profile & avatar
        reg = client.post(
            "/api/auth/register",
            json={
                "studentID": "202495001",
                "fullName": "E2E Omar",
                "email": "e2e_omar@zewailcity.edu.eg",
                "password": "StrongPass!2026",
            },
        )
        assert reg.status_code == 201

        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.get_json()["student"]["studentID"] == "202495001"

        prof = client.put(
            "/api/students/me",
            json={"major": "CSAI", "cohortYear": 2026, "bio": "Architecture & DevOps"},
        )
        assert prof.status_code == 200
        assert prof.get_json()["student"]["major"] == "CSAI"

        avatar_res = client.post(
            "/api/students/me/avatar",
            data={"avatar": (_make_png_bytes(), "avatar.png")},
            content_type="multipart/form-data",
        )
        assert avatar_res.status_code == 200

        # 3. Dashboard + Strategy-powered recommendations (FR-25)
        dash = client.get("/api/students/me/dashboard")
        assert dash.status_code == 200

        rec_major = client.get("/api/events/recommendations?strategy=major")
        assert rec_major.status_code == 200
        assert rec_major.get_json()["strategy"] == "major"

        rec_bad_limit = client.get("/api/events/recommendations?limit=abc")
        assert rec_bad_limit.status_code == 400

        venues = client.get("/api/venues")
        assert venues.status_code == 200
        venue_id = venues.get_json()["venues"][0]["venueID"]

        # 4. Student cannot access Admin endpoints (403)
        assert client.get("/api/admin/audit-logs").status_code == 403

        # 5. Logout -> Password Reset request -> MockNotificationAdapter captures token -> Reset -> Re-login
        assert client.post("/api/auth/logout").status_code == 200
        assert client.post("/api/auth/request-reset", json={}).status_code == 400

        reset_req = client.post(
            "/api/auth/request-reset",
            json={"email": "e2e_omar@zewailcity.edu.eg"},
        )
        assert reset_req.status_code == 200
        assert len(adapter.outbox) == 1
        reset_body = adapter.outbox[0]["body"]
        token = reset_body.split("reset_token=")[1].split()[0]

        reset_confirm = client.post(
            "/api/auth/reset-password",
            json={"token": token, "newPassword": "UpdatedPass!2027"},
        )
        assert reset_confirm.status_code == 200

        reused = client.post(
            "/api/auth/reset-password",
            json={"token": token, "newPassword": "AnotherPass!2028"},
        )
        assert reused.status_code == 400

        login_new = client.post(
            "/api/auth/login",
            json={"email": "e2e_omar@zewailcity.edu.eg", "password": "UpdatedPass!2027"},
        )
        assert login_new.status_code == 200
        assert client.post("/api/auth/logout").status_code == 200

        # 6. Admin login -> Official Event -> Audit Logs -> Second Admin Create & Deactivate
        admin_login = client.post(
            "/api/auth/login",
            json={"email": "admin@zewailcity.edu.eg", "password": "Admin@1234"},
        )
        assert admin_login.status_code == 200

        official = client.post(
            "/api/admin/events/official",
            json={
                "venue_id": venue_id,
                "title": "E2E University Convocation",
                "category": "Seminar",
                "eventDate": "2099-11-15",
                "startTime": "10:00",
                "endTime": "12:00",
                "capacity": 20,
            },
        )
        assert official.status_code == 201
        official_id = official.get_json()["event"]["eventID"]

        cancel_official = client.post(
            f"/api/admin/events/{official_id}/cancel",
            json={"reason": "E2E reschedule"},
        )
        assert cancel_official.status_code == 200

        new_admin = client.post(
            "/api/admin/admins",
            json={
                "email": "e2e_mod@zewailcity.edu.eg",
                "password": "ModPass!2026",
                "adminStaffEmail": "mod_staff@zewailcity.edu.eg",
                "departmentOffice": "Student Affairs",
                "permissionsLevel": "EVENT_MODERATOR",
            },
        )
        assert new_admin.status_code == 201
        new_admin_id = new_admin.get_json()["admin"]["adminID"]

        listed_admins = client.get("/api/admin/admins")
        assert listed_admins.status_code == 200
        assert len(listed_admins.get_json()["admins"]) >= 2

        deactivated = client.delete(f"/api/admin/admins/{new_admin_id}")
        assert deactivated.status_code == 200
        assert deactivated.get_json()["admin"]["isActive"] is False

        logs = client.get("/api/admin/audit-logs?actionType=ADMIN_DEACTIVATED&limit=5")
        assert logs.status_code == 200
        assert len(logs.get_json()["logs"]) >= 1


def test_e2e_http_error_statuses_and_missing_resources():
    """Verify standardized 400/401/403/404/409 JSON error handling without stack traces."""
    app = create_app("testing")
    with app.test_client() as client:
        # 400 missing login fields
        bad_login = client.post("/api/auth/login", json={})
        assert bad_login.status_code == 400

        # 409 duplicate registration
        dup_reg = client.post(
            "/api/auth/register",
            json={
                "studentID": "202400725",
                "fullName": "Duplicate Student",
                "email": "s-omar.ashraf@zewailcity.edu.eg",
                "password": "StrongPass!2026",
            },
        )
        assert dup_reg.status_code == 409

        # 404 non-existent API endpoint & missing uploaded file return sanitized 404 JSON
        missing_api = client.get("/api/does-not-exist")
        assert missing_api.status_code == 404
        assert "Traceback" not in missing_api.get_data(as_text=True)

        missing_upload = client.get("/uploads/avatars/no_such_file.png")
        assert missing_upload.status_code == 404

        # Login student -> missing avatar multipart returns 400
        assert (
            client.post(
                "/api/auth/login",
                json={"email": "s-omar.ashraf@zewailcity.edu.eg", "password": "Student@1234"},
            ).status_code
            == 200
        )
        no_avatar = client.post("/api/students/me/avatar", data={})
        assert no_avatar.status_code == 400


# =========================================================================
# Teammate [B3-01] Slots (Bonus 3):
# - Abdelrahman: Proposal -> Conflict Check -> Admin Approve -> Registration -> Ticket -> Check-In E2E
# - Ahmad: Club Charter -> Branding -> Membership -> Announcements -> Q&A -> Budget E2E
# =========================================================================
