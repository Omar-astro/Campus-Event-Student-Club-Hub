from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog


def _set_admin_session(client):
    with client.application.app_context():
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT u.userID, u.email, wa.adminID
                FROM WebsiteAdmin wa
                JOIN User u ON u.userID = wa.userID
                WHERE u.role = 'ADMIN' AND u.isVerified = 1
                ORDER BY wa.adminID ASC
                LIMIT 1
                """
            ).fetchone()
        finally:
            conn.close()

    with client.session_transaction() as sess:
        sess.clear()
        sess["userID"] = row["userID"]
        sess["email"] = row["email"]
        sess["role"] = "ADMIN"
    return dict(row)


def _set_student_session(client, student_id="202400725"):
    with client.application.app_context():
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT u.userID, u.email, s.studentID
                FROM Student s
                JOIN User u ON u.userID = s.userID
                WHERE s.studentID = ?
                """,
                (student_id,),
            ).fetchone()
        finally:
            conn.close()

    with client.session_transaction() as sess:
        sess.clear()
        sess["userID"] = row["userID"]
        sess["studentID"] = row["studentID"]
        sess["email"] = row["email"]
        sess["role"] = "STUDENT"


def _recipient_emails(app):
    return [entry["args"][0] for entry in app.sent_emails if entry.get("args")]


def test_admin_rbac_isolation_unauthenticated_and_student_blocked(client):
    """NFR-2: Unauthenticated -> 401 and authenticated STUDENT -> 403 on /api/admin/*."""
    admin_gets = [
        "/api/admin/proposals",
        "/api/admin/charters",
        "/api/admin/qa",
        "/api/admin/admins",
        "/api/admin/audit-logs",
        "/api/admin/venues",
    ]
    for path in admin_gets:
        assert client.get(path).status_code == 401
    assert client.post("/api/admin/proposals/1/approve").status_code == 401
    assert client.post("/api/admin/charters/1/approve").status_code == 401
    assert client.post("/api/admin/events/official", json={}).status_code == 401
    assert client.delete("/api/admin/admins/1").status_code == 401

    _set_student_session(client)
    for path in admin_gets:
        assert client.get(path).status_code == 403
    assert client.post("/api/admin/proposals/1/approve").status_code == 403
    assert client.post("/api/admin/charters/1/approve").status_code == 403
    assert client.post("/api/admin/qa/1/hide", json={"rationale": "x"}).status_code == 403
    assert client.delete("/api/admin/admins/1").status_code == 403


def test_proposal_approve_creates_event_audit_and_notifies_officers(client):
    """FR-17: Approving PENDING proposal commits Event, links proposal.event_id, logs & notifies."""
    _set_admin_session(client)
    proposals = client.get("/api/admin/proposals?status=PENDING").get_json()["proposals"]
    assert len(proposals) >= 1
    pid = proposals[0]["proposalID"]

    res = client.post(f"/api/admin/proposals/{pid}/approve")
    assert res.status_code == 200
    body = res.get_json()
    assert body["proposal"]["status"] == "APPROVED"
    assert body["proposal"]["event_id"] == body["event"]["eventID"]
    assert body["event"]["approvalStatus"] == "APPROVED"
    assert body["notifiedCount"] >= 1
    assert len(_recipient_emails(client.application)) >= 1

    logs = client.get("/api/admin/audit-logs?actionType=PROPOSAL_APPROVED").get_json()["logs"]
    assert any(log["targetEntity"] == f"EventProposal:{pid}" for log in logs)


def test_proposal_reject_requires_feedback_and_releases_venue_hold(client):
    """FR-17: Reject requires adminFeedback and frees the provisional venue timeslot."""
    _set_admin_session(client)
    proposals = client.get("/api/admin/proposals?status=PENDING").get_json()["proposals"]
    prop = proposals[0]
    pid = prop["proposalID"]

    assert client.post(f"/api/admin/proposals/{pid}/reject", json={"adminFeedback": "  "}).status_code == 400

    res = client.post(
        f"/api/admin/proposals/{pid}/reject",
        json={"adminFeedback": "Overlaps midterm week schedule."},
    )
    assert res.status_code == 200
    assert res.get_json()["proposal"]["status"] == "REJECTED"
    assert res.get_json()["proposal"]["adminFeedback"] == "Overlaps midterm week schedule."

    logs = client.get("/api/admin/audit-logs?actionType=PROPOSAL_REJECTED").get_json()["logs"]
    assert any(log["targetEntity"] == f"EventProposal:{pid}" for log in logs)

    # Provisional venue hold was released, so same venue/date/time is now open
    official_res = client.post(
        "/api/admin/events/official",
        json={
            "venue_id": prop["venue_id"],
            "title": "Reclaimed Slot Seminar",
            "description": "Official seminar using released slot",
            "category": "ACADEMIC",
            "eventDate": prop["requestedDate"],
            "startTime": prop["startTime"],
            "endTime": prop["endTime"],
            "capacity": min(prop["expectedAttendance"] or 10, prop["seatingCapacity"]),
        },
    )
    assert official_res.status_code == 201


def test_emergency_event_cancel_notifies_registered_and_bookmarked_students(client):
    """FR-17 & FR-08: Cancelling an event updates status, logs AuditLog, and emails union of students."""
    _set_admin_session(client)
    with client.application.app_context():
        conn = get_db_connection()
        try:
            expected_rows = conn.execute(
                """
                SELECT u.email FROM EventRegistration r
                JOIN Student s ON s.studentID = r.student_id
                JOIN User u ON u.userID = s.userID
                WHERE r.event_id = 1 AND r.status = 'REGISTERED'
                UNION
                SELECT u.email FROM Bookmark b
                JOIN Student s ON s.studentID = b.student_id
                JOIN User u ON u.userID = s.userID
                WHERE b.event_id = 1
                """
            ).fetchall()
            expected_emails = {r["email"] for r in expected_rows}
        finally:
            conn.close()

    res = client.post("/api/admin/events/1/cancel", json={"reason": "Speaker emergency reschedule"})
    assert res.status_code == 200
    body = res.get_json()
    assert body["event"]["approvalStatus"] == "CANCELLED"
    assert body["notifiedCount"] == len(expected_emails)
    assert expected_emails.issubset(set(_recipient_emails(client.application)))

    # Double cancellation rejected cleanly with 409
    assert client.post("/api/admin/events/1/cancel", json={"reason": "Again"}).status_code == 409

    logs = client.get("/api/admin/audit-logs?actionType=EVENT_CANCELLED").get_json()["logs"]
    assert any(log["targetEntity"] == "Event:1" for log in logs)


def test_charter_approve_creates_closed_club_and_president_atomically(client):
    """FR-19: Approving charter creates CLOSED Club, ACTIVE President membership & AuditLog."""
    _set_admin_session(client)
    charters = client.get("/api/admin/charters?status=PENDING").get_json()["charters"]
    assert len(charters) >= 1
    charter = charters[0]

    res = client.post(f"/api/admin/charters/{charter['charterID']}/approve")
    assert res.status_code == 200
    body = res.get_json()
    assert body["charter"]["status"] == "APPROVED"
    assert body["club"]["name"] == charter["proposedClubName"]
    assert body["club"]["recruitmentStatus"] == "CLOSED"
    assert body["membership"]["student_id"] == charter["founder_id"]
    assert body["membership"]["status"] == "ACTIVE"
    assert body["membership"]["officerRoleTitle"] == "President"

    logs = client.get("/api/admin/audit-logs?actionType=CHARTER_APPROVED").get_json()["logs"]
    assert any(log["targetEntity"] == f"Club:{body['club']['clubID']}" for log in logs)
    assert len(_recipient_emails(client.application)) >= 1


def test_charter_approve_mid_transaction_failure_rolls_back(client, monkeypatch):
    """NFR-4: Simulated failure mid charter approval rolls back Club, Membership & Charter."""
    _set_admin_session(client)
    charters = client.get("/api/admin/charters?status=PENDING").get_json()["charters"]
    cid = charters[0]["charterID"]
    club_name = charters[0]["proposedClubName"]

    def crash_audit(*args, **kwargs):
        raise RuntimeError("Simulated database failure mid charter activation")

    monkeypatch.setattr(AuditLog, "record", classmethod(lambda cls, *a, **kw: crash_audit(*a, **kw)))

    res = client.post(f"/api/admin/charters/{cid}/approve")
    assert res.status_code >= 400

    with client.application.app_context():
        conn = get_db_connection()
        try:
            orphan_club = conn.execute("SELECT 1 FROM Club WHERE name = ?", (club_name,)).fetchone()
            charter_row = conn.execute(
                "SELECT status FROM ClubCharterRequest WHERE charterID = ?", (cid,)
            ).fetchone()
            assert orphan_club is None
            assert charter_row["status"] == "PENDING"
        finally:
            conn.close()


def test_charter_revision_and_reject_require_feedback_notes(client):
    """FR-19: Revision and rejection require non-empty feedbackNotes and record AuditLog."""
    _set_admin_session(client)
    cid1 = client.get("/api/admin/charters?status=PENDING").get_json()["charters"][0]["charterID"]

    assert client.post(f"/api/admin/charters/{cid1}/revision", json={"feedbackNotes": ""}).status_code == 400
    assert client.post(f"/api/admin/charters/{cid1}/reject", json={}).status_code == 400

    rev_res = client.post(
        f"/api/admin/charters/{cid1}/revision",
        json={"feedbackNotes": "Attach signed advisor letter in constitution."},
    )
    assert rev_res.status_code == 200
    assert rev_res.get_json()["charter"]["status"] == "REVISION_REQUESTED"

    # Insert a second pending charter request to test rejection
    with client.application.app_context():
        with write_transaction() as conn:
            cur = conn.execute(
                """
                INSERT INTO ClubCharterRequest (
                    founder_id, proposedClubName, category, mission,
                    constitutionDocUrl, advisorName, advisorEmail, status, submittedAt
                ) VALUES (
                    '202400725', 'Solar Racing Society', 'ENGINEERING', 'Build solar vehicles',
                    'https://zewailcity.edu.eg/charter.pdf', 'Dr. Advisor', 'advisor@zewailcity.edu.eg',
                    'PENDING', datetime('now')
                )
                """
            )
            cid2 = cur.lastrowid

    rej_res = client.post(
        f"/api/admin/charters/{cid2}/reject",
        json={"feedbackNotes": "Overlaps existing Motorsport team charter."},
    )
    assert rej_res.status_code == 200
    assert rej_res.get_json()["charter"]["status"] == "REJECTED"

    rev_logs = client.get("/api/admin/audit-logs?actionType=CHARTER_REVISION_REQUESTED").get_json()["logs"]
    rej_logs = client.get("/api/admin/audit-logs?actionType=CHARTER_REJECTED").get_json()["logs"]
    assert any(l["targetEntity"] == f"ClubCharterRequest:{cid1}" for l in rev_logs)
    assert any(l["targetEntity"] == f"ClubCharterRequest:{cid2}" for l in rej_logs)


def test_official_event_publish_host_display_and_venue_conflict(client):
    """FR-20: Official event uses club_id=NULL -> 'University Administration' and blocks venue conflicts."""
    _set_admin_session(client)
    payload = {
        "venue_id": 1,
        "title": "Dean's Honors Convocation",
        "description": "Annual academic excellence recognition.",
        "category": "ACADEMIC",
        "majorFocus": None,
        "eventDate": "2026-12-20",
        "startTime": "11:00",
        "endTime": "13:00",
        "capacity": 20,
    }
    res = client.post("/api/admin/events/official", json=payload)
    assert res.status_code == 201
    event = res.get_json()["event"]
    assert event["club_id"] is None
    assert event["hostName"] == "University Administration"

    public_ev = client.get(f"/api/events/{event['eventID']}").get_json()
    assert public_ev["hostName"] == "University Administration"

    conflict_res = client.post(
        "/api/admin/events/official",
        json={**payload, "title": "Conflicting Official Event", "startTime": "12:00", "endTime": "14:00"},
    )
    assert conflict_res.status_code == 409


def test_qa_moderation_hide_post_audit_and_visibility(client):
    """FR-20: Hiding Q&A thread requires rationale, sets isHidden=1, and writes immutable AuditLog."""
    _set_admin_session(client)
    qa_list = client.get("/api/admin/qa?include_hidden=true").get_json()["questions"]
    assert len(qa_list) >= 1
    target_qa = next(q for q in qa_list if not q["isHidden"])
    qid = target_qa["qaID"]

    assert client.post(f"/api/admin/qa/{qid}/hide", json={"rationale": "   "}).status_code == 400

    res = client.post(
        f"/api/admin/qa/{qid}/hide",
        json={"rationale": "Contains personal phone number violation"},
    )
    assert res.status_code == 200
    assert res.get_json()["question"]["isHidden"] == 1

    visible_only = client.get("/api/admin/qa?include_hidden=false").get_json()["questions"]
    assert all(q["qaID"] != qid for q in visible_only)

    public_qa = client.get(f"/api/clubs/{target_qa['club_id']}/qa")
    if public_qa.status_code == 200:
        public_items = public_qa.get_json().get("questions", [])
        assert all(q["qaID"] != qid for q in public_items)

    logs = client.get("/api/admin/audit-logs?actionType=POST_HIDDEN").get_json()["logs"]
    match = next(l for l in logs if l["targetEntity"] == f"QuestionAnswer:{qid}")
    assert match["details"] == "Contains personal phone number violation"
    assert match["user_id"] is not None
    assert match["timestamp"]


def test_min_one_admin_invariant_and_two_admin_deactivation(client):
    """FR-20 & Constraint #6: Cannot deactivate last active admin (409), succeeds when >= 2 exist."""
    sole_admin = _set_admin_session(client)

    sole_del = client.delete(f"/api/admin/admins/{sole_admin['adminID']}")
    assert sole_del.status_code == 409
    assert "Minimum 1 Administrator Required" in sole_del.get_json()["error"]

    create_res = client.post(
        "/api/admin/admins",
        json={
            "email": "moderator2@zewailcity.edu.eg",
            "password": "ModPass!2026",
            "adminStaffEmail": "moderator2@zewailcity.edu.eg",
            "departmentOffice": "Student Affairs",
            "permissionsLevel": "EVENT_MODERATOR",
        },
    )
    assert create_res.status_code == 201
    mod_admin = create_res.get_json()["admin"]
    assert len(client.get("/api/admin/admins").get_json()["admins"]) == 2

    # Deactivating one of two admins succeeds
    del_res = client.delete(f"/api/admin/admins/{mod_admin['adminID']}")
    assert del_res.status_code == 200
    assert del_res.get_json()["admin"]["isActive"] is False

    # Sole remaining admin is still protected by the Min-1 invariant
    assert client.delete(f"/api/admin/admins/{sole_admin['adminID']}").status_code == 409

    logs = client.get("/api/admin/audit-logs?actionType=ADMIN_DEACTIVATED").get_json()["logs"]
    assert any(l["targetEntity"] == f"WebsiteAdmin:{mod_admin['adminID']}" for l in logs)
