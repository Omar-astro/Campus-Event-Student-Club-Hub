"""
=========================================================================
[B3-01] BONUS 3 (+1.0 Grade): Flask app.test_client() E2E Integration Suite
Owner: Team 17 (Shared)
- Omar Ashraf (202400725): Auth, Profile, FR-25 Recommendations, Admin Governance,
  Error Handling & Pattern Integration E2E tests.
- Ahmad Magdy (202400517): Club, Content, Budget & Club Rating E2E integration tests.
- Abdelrahman Rabee (202400911): Event, Proposal, Waitlist & Charter E2E tests.
=========================================================================
"""

import io
from PIL import Image

from src.app import create_app
from src.patterns import DatabaseManager, MockNotificationAdapter
from src.repositories.club_repository import ClubCharterRepository, MembershipRepository


def _make_png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(11, 37, 69)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def _login_as(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# =========================================================================
# Omar Ashraf — Auth, Profile, FR-25, Admin Governance & Error Handling E2E
# =========================================================================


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

        login_new = _login_as(client, "e2e_omar@zewailcity.edu.eg", "UpdatedPass!2027")
        assert login_new.status_code == 200
        assert client.post("/api/auth/logout").status_code == 200

        # 6. Admin login -> Official Event -> Audit Logs -> Second Admin Create & Deactivate
        admin_login = _login_as(client, "admin@zewailcity.edu.eg", "Admin@1234")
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
        assert _login_as(client, "s-omar.ashraf@zewailcity.edu.eg", "Student@1234").status_code == 200
        no_avatar = client.post("/api/students/me/avatar", data={})
        assert no_avatar.status_code == 400


# =========================================================================
# Ahmad Magdy — Club, Content, Budget & Rating E2E Integration Tests
# =========================================================================


def test_e2e_club_content_budget_and_rating_journey(client):
    # 1. Public directory & showcase (FR-09)
    res_list = client.get("/api/clubs")
    assert res_list.status_code == 200
    clubs = res_list.get_json()["clubs"]
    assert len(clubs) >= 1

    # 2. Officer logs in (Ahmad is President of club 1 in seed.sql)
    assert _login_as(client, "s-ahmad.magdy@zewailcity.edu.eg", "Student@1234").status_code == 200

    # Officer updates Mission & Vision + Recruitment (FR-15)
    res_showcase = client.put(
        "/api/clubs/1/showcase",
        json={
            "mission": "Build campus AI projects.",
            "vision": "",
            "meetingSchedule": "Sundays 4 PM   Hall B",
            "contactEmail": "ai@zewailcity.edu.eg",
        },
    )
    assert res_showcase.status_code == 200

    res_rec = client.patch("/api/clubs/1/recruitment", json={"recruitmentStatus": "OPEN"})
    assert res_rec.status_code == 200

    # Officer publishes & pins an announcement (FR-13)
    res_ann = client.post(
        "/api/clubs/1/announcements",
        json={"title": "Kickoff Meeting", "content": "Join us Sunday!", "isPinned": True},
    )
    assert res_ann.status_code == 201
    ann_id = res_ann.get_json()["announcement"]["announcementID"]

    # Officer logs a budget expense and an over-budget warning (FR-13)
    initial_balance = client.get("/api/clubs/1/budget").get_json()["summary"]["budgetBalance"]

    res_exp = client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": 500, "allocation": "Event Supplies", "note": "Posters"},
    )
    assert res_exp.status_code == 201
    after_exp_balance = res_exp.get_json()["summary"]["budgetBalance"]
    assert after_exp_balance == round(initial_balance - 500, 2)

    res_over = client.post(
        "/api/clubs/1/budget",
        json={
            "entryType": "EXPENSE",
            "amount": after_exp_balance + 1000,
            "allocation": "Equipment & Hardware",
            "note": "Test over-budget warning",
        },
    )
    assert res_over.status_code == 201
    assert res_over.get_json()["budgetWarning"] is True

    # Officer cannot rate their own club (403)
    assert client.post("/api/clubs/1/rate", json={"rating": 5}).status_code == 403

    # 3. Regular student joins club 1, reads announcements, asks Q&A, and rates the club
    client.post("/api/auth/logout")
    assert _login_as(client, "s-mazen.mohamed@zewailcity.edu.eg", "Student@1234").status_code == 200

    res_apply = client.post(
        "/api/clubs/1/apply",
        json={"committeePreference": "Technical", "statement": "Excited to join!"},
    )
    assert res_apply.status_code in (201, 409)

    assert client.get("/api/clubs/1/announcements").status_code == 200
    res_q = client.post("/api/clubs/1/qa", json={"questionText": "Where is the lab?"})
    assert res_q.status_code == 201
    qa_id = res_q.get_json()["question"]["qaID"]

    # Invalid rating rejected (400), valid member rating saved (200)
    assert client.post("/api/clubs/1/rate", json={"rating": 6}).status_code == 400
    res_rate = client.post("/api/clubs/1/rate", json={"rating": 4})
    assert res_rate.status_code == 200
    assert res_rate.get_json()["ratingSum"] >= 4

    clubs_after = client.get("/api/clubs").get_json()["clubs"]
    club1 = next(c for c in clubs_after if c["clubID"] == 1)
    assert club1["ratingSum"] >= 4

    # 4. Officer answers & resolves Q&A, then deletes test announcement
    client.post("/api/auth/logout")
    assert _login_as(client, "s-ahmad.magdy@zewailcity.edu.eg", "Student@1234").status_code == 200
    assert client.post(f"/api/clubs/1/qa/{qa_id}/answer", json={"answerText": "Room 201."}).status_code == 200
    assert client.patch(f"/api/clubs/1/qa/{qa_id}/resolve", json={"isResolved": True}).status_code == 200
    assert client.delete(f"/api/clubs/1/announcements/{ann_id}").status_code == 200

    # 5. Verify MembershipRepository & ClubCharterRepository read helpers
    with client.application.app_context():
        mem_repo = MembershipRepository()
        assert mem_repo.table_name == "Membership"
        assert mem_repo.get_student_membership("202400517", 1) is not None
        assert isinstance(mem_repo.list_pending_queue(1), list)

        charter_repo = ClubCharterRepository()
        assert charter_repo.table_name == "ClubCharterRequest"
        assert isinstance(charter_repo.is_name_available("Unique Future Club"), bool)
        assert isinstance(charter_repo.list_by_founder("202400517"), list)


# =========================================================================
# Abdelrahman Rabee — Event, Proposal, Waitlist & Charter E2E Tests
# =========================================================================

_ADMIN = ("admin@zewailcity.edu.eg", "Admin@1234")
_OFFICER = ("s-abdelrahman.rabee@zewailcity.edu.eg", "Student@1234")


def _logged_in(app, email, password):
    api = app.test_client()
    res = api.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return api


def _new_student(app, number):
    email = f"s-e2e{number}@zewailcity.edu.eg"
    res = app.test_client().post("/api/auth/register", json={
        "studentID": f"2026880{number:02d}", "fullName": f"E2E Student {number}",
        "email": email, "password": "StrongPass!2026"})
    assert res.status_code == 201
    return _logged_in(app, email, "StrongPass!2026")


def _officer_club_id(officer):
    dashboard = officer.get("/api/students/me/dashboard").get_json()
    return next(m["clubID"] for m in dashboard["club_memberships"]
                if m["status"] == "ACTIVE" and m["officerRoleTitle"])


def _proposal_body(officer, **changes):
    venue_id = officer.get("/api/venues").get_json()["venues"][0]["venueID"]
    return {"venue_id": venue_id, "title": "E2E Robotics Night", "category": "Workshop",
            "requestedDate": "2031-03-10", "startTime": "10:00", "endTime": "12:00",
            "expectedAttendance": 1, **changes}


def test_e2e_proposal_approval_registration_waitlist_and_checkin(client):
    app = client.application
    officer = _logged_in(app, *_OFFICER)
    admin = _logged_in(app, *_ADMIN)
    club_id = _officer_club_id(officer)
    body = _proposal_body(officer)
    proposals = f"/api/clubs/{club_id}/proposals"

    assert officer.post("/api/proposals/check-conflict", json=body).get_json()["available"]
    submitted = officer.post(proposals, json=body)
    assert submitted.status_code == 201
    proposal_id = submitted.get_json()["proposal"]["proposalID"]

    clash = officer.post("/api/proposals/check-conflict", json=body).get_json()
    assert not clash["available"] and clash["suggestedSlots"]
    assert officer.post(proposals, json=body).status_code == 409

    approved = admin.post(f"/api/admin/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    event_id = approved.get_json()["event"]["eventID"]

    first, second = _new_student(app, 1), _new_student(app, 2)
    register = f"/api/events/{event_id}/register"
    ticket = first.post(register)
    assert ticket.status_code == 201 and ticket.get_json()["ticketCode"].startswith("ZP-")
    assert second.post(register).status_code == 409
    waitlist = f"/api/events/{event_id}/waitlist"
    assert second.post(waitlist).get_json() == {"position": 1}
    assert first.delete(register).status_code == 200

    roster = officer.get(f"/api/events/{event_id}/roster").get_json()["roster"]
    assert [row["studentID"] for row in roster] == ["202688002"]
    checkin = officer.patch(
        f"/api/events/{event_id}/roster/{roster[0]['registrationID']}",
        json={"attendanceStatus": "PRESENT"})
    assert checkin.status_code == 200
    assert checkin.get_json()["registration"]["checkedInAt"]


def test_e2e_rejected_proposal_is_edited_resubmitted_and_approved(client):
    app = client.application
    officer = _logged_in(app, *_OFFICER)
    admin = _logged_in(app, *_ADMIN)
    club_id = _officer_club_id(officer)
    proposals = f"/api/clubs/{club_id}/proposals"

    proposal_id = officer.post(
        proposals, json=_proposal_body(officer)).get_json()["proposal"]["proposalID"]
    rejected = admin.post(f"/api/admin/proposals/{proposal_id}/reject",
                          json={"adminFeedback": "Pick a later time."})
    assert rejected.status_code == 200

    edited = officer.put(f"{proposals}/{proposal_id}",
                         json={"startTime": "14:00", "endTime": "16:00"})
    assert edited.status_code == 200
    assert edited.get_json()["proposal"]["status"] == "PENDING"

    approved = admin.post(f"/api/admin/proposals/{proposal_id}/approve")
    assert approved.status_code == 200
    assert approved.get_json()["event"]["startTime"] == "14:00"
    assert officer.put(f"{proposals}/{proposal_id}", json={}).status_code == 409


def test_e2e_charter_revision_resubmit_and_approval(client):
    app = client.application
    founder = _new_student(app, 3)
    admin = _logged_in(app, *_ADMIN)
    charter = {
        "proposedClubName": "E2E Astronomy Circle", "category": "ARTS",
        "mission": "Observe the night sky together.",
        "constitutionDocUrl": "https://example.org/constitution.pdf",
        "advisorName": "Dr. Salma Hassan", "advisorEmail": "salma.hassan@zewailcity.edu.eg",
    }
    submitted = founder.post("/api/charters", json=charter)
    assert submitted.status_code == 201
    charter_id = submitted.get_json()["charter"]["charterID"]

    revision = admin.post(f"/api/admin/charters/{charter_id}/revision",
                          json={"feedbackNotes": "Expand the mission."})
    assert revision.status_code == 200
    resubmitted = founder.put(f"/api/charters/{charter_id}",
                              json={**charter, "mission": "Monthly observation nights."})
    assert resubmitted.get_json()["charter"]["status"] == "PENDING"

    assert admin.post(f"/api/admin/charters/{charter_id}/approve").status_code == 200
    club_id = _officer_club_id(founder)
    assert founder.get(f"/api/clubs/{club_id}/proposals").status_code == 200
