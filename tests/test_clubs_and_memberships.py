# ============================================================================
# Zewail Pulse — Clubs & Memberships Tests (FR-09..FR-12)
# Reference: SRS FR-09..FR-12, NFR-5 & SDD Figure 4.5
# ============================================================================

# [PH-70] Test Cases for Club Directory, Applications, Concurrent Review & Handover

from concurrent.futures import ThreadPoolExecutor
from src.db import get_db_connection
from src.models.membership import Membership, MembershipError
from src.services.email_service import EmailService


def _set_student_session(client, student_id: str, email: str, user_id: int = 10) -> None:
    """Populate Flask session directly for test isolation."""
    with client.session_transaction() as sess:
        sess["userID"] = user_id
        sess["studentID"] = student_id
        sess["email"] = email
        sess["role"] = "STUDENT"


def test_club_directory_category_filtering_and_showcase(client):
    """Scenarios 9.1, 9.2: Filter clubs by category/search and fetch club showcase details."""
    resp = client.get("/api/clubs?category=ENGINEERING")
    assert resp.status_code == 200
    data = resp.get_json()
    names = [c["name"] for c in data["clubs"]]
    assert "AI Club" in names
    assert "Science Club" not in names

    search_resp = client.get("/api/clubs?q=Quantum")
    assert search_resp.status_code == 200
    assert search_resp.get_json()["count"] == 0

    showcase_resp = client.get("/api/clubs/1")
    assert showcase_resp.status_code == 200
    club = showcase_resp.get_json()["club"]
    assert club["name"] == "AI Club"
    assert len(club["officers"]) >= 1


def test_join_open_club_auto_activates_vs_by_application_pending(client):
    """Scenarios 10.1, 10.2: OPEN club auto-activates; BY_APPLICATION club creates PENDING."""
    _set_student_session(client, "202400725", "202400725@zewailcity.edu.eg", user_id=2)

    open_resp = client.post(
        "/api/clubs/4/apply",
        json={"committeePreference": "Volunteering", "statement": "Excited to volunteer!"},
    )
    assert open_resp.status_code == 201
    assert open_resp.get_json()["membership"]["status"] == "ACTIVE"

    app_resp = client.post(
        "/api/clubs/2/apply",
        json={"committeePreference": "Research", "statement": "I want to join physics research."},
    )
    assert app_resp.status_code == 201
    assert app_resp.get_json()["membership"]["status"] == "PENDING"


def test_duplicate_pending_application_and_closed_club_blocked(client):
    """Scenario 10.3 & UC-10 Ext 1a: Duplicate pending/active blocked with 409; CLOSED blocked."""
    _set_student_session(client, "202400002", "omar@zewailcity.edu.eg", user_id=5)

    # 202400002 already has a seeded PENDING application for AI Club (club 1)
    dup_resp = client.post(
        "/api/clubs/1/apply",
        json={"committeePreference": "Development", "statement": "Applying again."},
    )
    assert dup_resp.status_code == 409

    # Creative Arts Club (club 3) has recruitmentStatus = 'CLOSED'
    closed_resp = client.post(
        "/api/clubs/3/apply",
        json={"committeePreference": "Design", "statement": "Trying closed club."},
    )
    assert closed_resp.status_code == 403


def test_officer_approve_and_reject_with_feedback_note(client, monkeypatch):
    """Scenarios 11.1, 11.2: Officer approves and rejects pending applications with feedback."""
    sent_emails = []
    monkeypatch.setattr(
        EmailService,
        "send_membership_decision_email",
        staticmethod(lambda to_email, club_name, status, note: sent_emails.append((to_email, club_name, status, note))),
    )

    # Approve 202400002's pending application to AI Club (club 1) as AI Club President (202400001)
    _set_student_session(client, "202400001", "ahmed@zewailcity.edu.eg", user_id=4)
    queue_resp = client.get("/api/clubs/1/applications")
    assert queue_resp.status_code == 200
    apps = queue_resp.get_json()["applications"]
    assert len(apps) >= 1
    ai_app_id = apps[0]["membershipID"]

    approve_resp = client.patch(
        f"/api/memberships/{ai_app_id}/decision",
        json={"decision": "APPROVE", "committeeAssigned": "Development", "reviewNote": "Welcome aboard!"},
    )
    assert approve_resp.status_code == 200
    assert approve_resp.get_json()["membership"]["status"] == "ACTIVE"
    assert sent_emails[-1][2] == "ACTIVE"

    # Reject 202500005's pending application to Science Club (club 2) as Event Head (202300003)
    _set_student_session(client, "202300003", "nour@zewailcity.edu.eg", user_id=6)
    sci_queue = client.get("/api/clubs/2/applications").get_json()["applications"]
    assert len(sci_queue) >= 1
    sci_app_id = sci_queue[0]["membershipID"]

    reject_resp = client.patch(
        f"/api/memberships/{sci_app_id}/decision",
        json={"decision": "REJECT", "reviewNote": "Please apply next semester."},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.get_json()["membership"]["status"] == "REJECTED"
    assert sent_emails[-1][2] == "REJECTED"
    assert sent_emails[-1][3] == "Please apply next semester."


def test_concurrent_officer_decision_returns_409_already_processed(client):
    """Scenario 11.3, NFR-5: Concurrent officer decisions allow only 1 winner and return 409 to others."""
    app = client.application
    with app.app_context():
        pending = Membership.getPendingQueue(1)
        assert len(pending) >= 1
        target_id = pending[0]["membershipID"]

    def try_decide(decision: str):
        with app.app_context():
            try:
                res = Membership.decide(target_id, 1, decision, "Development", "Concurrent check")
                return ("OK", res["status"])
            except MembershipError as exc:
                return ("ERR", exc.status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(try_decide, ["APPROVE", "REJECT"]))

    ok_results = [r for r in results if r[0] == "OK"]
    err_results = [r for r in results if r[0] == "ERR"]
    assert len(ok_results) == 1
    assert len(err_results) == 1
    assert err_results[0][1] == 409


def test_member_leave_and_sole_officer_exit_blocked(client):
    """Scenarios 12.1, 12.3: Regular member leaves cleanly; sole officer exit is blocked with 409."""
    # Regular member 202401001 leaves AI Club (club 1)
    _set_student_session(client, "202401001", "202401001@zewailcity.edu.eg", user_id=3)
    leave_resp = client.post("/api/clubs/1/leave")
    assert leave_resp.status_code == 200
    assert leave_resp.get_json()["membership"]["status"] == "INACTIVE"

    # Sole officer 202300003 cannot leave Science Club (club 2) without handover
    _set_student_session(client, "202300003", "nour@zewailcity.edu.eg", user_id=6)
    blocked_resp = client.post("/api/clubs/2/leave")
    assert blocked_resp.status_code == 409


def test_president_handover_updates_role_and_writes_audit_log(client):
    """Scenario 12.2: President transfers leadership to active member and logs LEADERSHIP_HANDOVER."""
    _set_student_session(client, "202400001", "ahmed@zewailcity.edu.eg", user_id=4)

    resp = client.post(
        "/api/clubs/1/handover",
        json={"successorStudentID": "202401001", "roleTitle": "President"},
    )
    assert resp.status_code == 200
    handover = resp.get_json()["handover"]
    assert handover["toStudentID"] == "202401001"
    assert handover["fromStudentID"] == "202400001"
    assert handover["roleTitle"] == "President"

    with client.application.app_context():
        conn = get_db_connection()
        try:
            audit = conn.execute(
                "SELECT actionType, targetEntity FROM AuditLog WHERE actionType = 'LEADERSHIP_HANDOVER' ORDER BY logID DESC LIMIT 1"
            ).fetchone()
            assert audit is not None
            assert audit["targetEntity"] == "club:1"
        finally:
            conn.close()
