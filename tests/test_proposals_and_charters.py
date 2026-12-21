from concurrent.futures import ThreadPoolExecutor

import pytest

from src.controllers.charter_controller import charter_bp
from src.controllers.proposal_controller import proposal_bp
from src.db import get_db_connection
from src.models import audit_log as audit_log_module
from src.models.audit_log import AuditLog
from src.models.club_charter_request import CharterNotFoundError, ClubCharterRequest
from src.models.event_proposal import ConflictError, EventProposal, VenueConflictError
from src.models.venue import Venue

OFFICER_CLUB1 = ("202400001", "ahmed@zewailcity.edu.eg", 9)
OFFICER_CLUB2 = ("202300003", "nour@zewailcity.edu.eg", 11)
PLAIN_STUDENT = ("202300142", "s@zewailcity.edu.eg", 5)

FREE_DATE = "2031-03-01"


@pytest.fixture
def seeded_event_date(client):
    """Date of seeded Event 1 (Venue 1, 14:00-17:00); seed.sql computes it relative to 'now'."""
    with client.application.app_context():
        conn = get_db_connection()
        try:
            return conn.execute("SELECT eventDate FROM Event WHERE eventID = 1").fetchone()["eventDate"]
        finally:
            conn.close()


@pytest.fixture
def api(client):
    """Register the Phase 5 blueprints if the app factory has not done so yet."""
    for bp in (proposal_bp, charter_bp):
        if bp.name not in client.application.blueprints:
            client.application.register_blueprint(bp)
    return client


def _login(client, who):
    student_id, email, user_id = who
    with client.session_transaction() as sess:
        sess["userID"] = user_id
        sess["studentID"] = student_id
        sess["email"] = email
        sess["role"] = "STUDENT"


def _proposal(**overrides):
    body = {
        "venue_id": 2,
        "title": "Hack Night",
        "description": "Overnight hackathon",
        "category": "Academic",
        "requestedDate": FREE_DATE,
        "startTime": "10:00",
        "endTime": "12:00",
        "expectedAttendance": 20,
    }
    body.update(overrides)
    return body


def _charter(**overrides):
    body = {
        "proposedClubName": "Chess Society",
        "category": "ARTS",
        "mission": "Promote chess on campus.",
        "constitutionDocUrl": "https://example.org/constitution.pdf",
        "advisorName": "Dr. Salma Hassan",
        "advisorEmail": "salma.hassan@zewailcity.edu.eg",
    }
    body.update(overrides)
    return body

def test_officer_submits_clean_proposal_creates_pending_hold(api):
    _login(api, OFFICER_CLUB1)
    resp = api.post("/api/clubs/1/proposals", json=_proposal())
    assert resp.status_code == 201
    proposal = resp.get_json()["proposal"]
    assert proposal["status"] == "PENDING"
    assert proposal["club_id"] == 1
    assert proposal["venue_id"] == 2

    listing = api.get("/api/clubs/1/proposals").get_json()["proposals"]
    mine = [p for p in listing if p["proposalID"] == proposal["proposalID"]]
    assert len(mine) == 1 and mine[0]["status"] == "PENDING"


def test_proposal_overlapping_approved_event_returns_409_with_suggestions(api, seeded_event_date):
    _login(api, OFFICER_CLUB1)
    resp = api.post(
        "/api/clubs/1/proposals",
        json=_proposal(venue_id=1, requestedDate=seeded_event_date,
                       startTime="15:00", endTime="16:00", expectedAttendance=20),
    )
    assert resp.status_code == 409
    data = resp.get_json()
    assert any(c["type"] == "EVENT" for c in data["conflicts"])
    assert data["suggestedSlots"], "officer must be offered open slots"
    for slot in data["suggestedSlots"]:
        assert slot["endTime"] <= "14:00" or slot["startTime"] >= "17:00"


def test_proposal_overlapping_pending_proposal_is_blocked(api):
    _login(api, OFFICER_CLUB1)
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 201

    _login(api, OFFICER_CLUB2)
    resp = api.post("/api/clubs/2/proposals", json=_proposal(startTime="11:00", endTime="13:00"))
    assert resp.status_code == 409
    assert any(c["type"] == "PROPOSAL" for c in resp.get_json()["conflicts"])


def test_back_to_back_slots_do_not_conflict(api, seeded_event_date):
    _login(api, OFFICER_CLUB1)
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 201
    assert api.post("/api/clubs/1/proposals",
                    json=_proposal(startTime="12:00", endTime="13:00")).status_code == 201
    assert api.post(
        "/api/clubs/1/proposals",
        json=_proposal(venue_id=1, requestedDate=seeded_event_date,
                       startTime="12:00", endTime="14:00", expectedAttendance=10),
    ).status_code == 201


def test_expected_attendance_above_venue_capacity_returns_400(api):
    _login(api, OFFICER_CLUB1)
    resp = api.post("/api/clubs/1/proposals", json=_proposal(venue_id=4, expectedAttendance=31))
    assert resp.status_code == 400
    assert "capacity" in resp.get_json()["error"].lower()


@pytest.mark.parametrize(
    "override",
    [
        {"title": ""},
        {"title": "x" * 121},
        {"requestedDate": "01-03-2031"},
        {"startTime": "13:00", "endTime": "12:00"},
        {"startTime": "25:00"},
        {"expectedAttendance": 0},
        {"expectedAttendance": "20"},
        {"venue_id": 999},
    ],
)
def test_invalid_proposal_payloads_return_400(api, override):
    _login(api, OFFICER_CLUB1)
    assert api.post("/api/clubs/1/proposals", json=_proposal(**override)).status_code == 400


def test_withdraw_pending_proposal_releases_the_slot(api):
    _login(api, OFFICER_CLUB1)
    created = api.post("/api/clubs/1/proposals", json=_proposal()).get_json()["proposal"]

    blocked = api.post("/api/proposals/check-conflict", json=_proposal()).get_json()
    assert blocked["available"] is False

    resp = api.delete(f"/api/clubs/1/proposals/{created['proposalID']}")
    assert resp.status_code == 200
    assert resp.get_json()["proposal"]["status"] == "WITHDRAWN"

    freed = api.post("/api/proposals/check-conflict", json=_proposal()).get_json()
    assert freed["available"] is True
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 201

    assert api.delete(f"/api/clubs/1/proposals/{created['proposalID']}").status_code == 409


def test_proposal_endpoints_enforce_authentication_and_club_officer_role(api):
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 401
    assert api.post("/api/proposals/check-conflict", json=_proposal()).status_code == 401

    _login(api, PLAIN_STUDENT)
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 403

    _login(api, OFFICER_CLUB2)  
    assert api.post("/api/clubs/1/proposals", json=_proposal()).status_code == 403
    assert api.get("/api/clubs/1/proposals").status_code == 403


def test_officer_cannot_withdraw_another_clubs_proposal(api):
    _login(api, OFFICER_CLUB1)
    pid = api.post("/api/clubs/1/proposals", json=_proposal()).get_json()["proposal"]["proposalID"]

    _login(api, OFFICER_CLUB2)
    assert api.delete(f"/api/clubs/2/proposals/{pid}").status_code == 404
    _login(api, OFFICER_CLUB1)
    listing = api.get("/api/clubs/1/proposals").get_json()["proposals"]
    assert next(p for p in listing if p["proposalID"] == pid)["status"] == "PENDING"


def test_venues_endpoint_lists_all_campus_venues(api):
    resp = api.get("/api/venues")
    assert resp.status_code == 200
    venues = resp.get_json()["venues"]
    assert {v["venueID"] for v in venues} == {1, 2, 3, 4}


def test_venue_engine_excludes_own_proposal_and_suggests_non_overlapping_slots(api):
    with api.application.app_context():
        proposal = EventProposal.submit(1, 2, "Talk", "d", "Academic", FREE_DATE, "10:00", "12:00", 20)
        pid = proposal["proposalID"]

        available, conflicts = Venue.isAvailable(2, FREE_DATE, "10:30", "11:30")
        assert available is False and conflicts[0]["id"] == pid

        available, _ = Venue.isAvailable(2, FREE_DATE, "10:30", "11:30", exclude_proposal_id=pid)
        assert available is True

        slots = Venue.suggestOpenSlots(2, FREE_DATE, duration_minutes=120)
        assert 1 <= len(slots) <= 5
        for slot in slots:
            assert slot["endTime"] <= "10:00" or slot["startTime"] >= "12:00"
            assert "08:00" <= slot["startTime"] and slot["endTime"] <= "21:00"
        ordered = sorted(slots, key=lambda s: s["startTime"])
        for first, second in zip(ordered, ordered[1:]):
            assert first["endTime"] <= second["startTime"] 


def test_concurrent_proposals_for_same_slot_allow_exactly_one_winner(api):
    """NFR-5: BEGIN IMMEDIATE makes the check-and-hold atomic."""
    app = api.application
    attempts = 12

    def attempt(i):
        with app.app_context():
            try:
                return ("OK", EventProposal.submit(
                    1, 2, f"Race {i}", "d", "Academic", FREE_DATE, "10:00", "12:00", 10
                )["proposalID"])
            except VenueConflictError:
                return ("CONFLICT", None)

    with ThreadPoolExecutor(max_workers=attempts) as pool:
        results = list(pool.map(attempt, range(attempts)))

    assert sum(1 for r in results if r[0] == "OK") == 1
    assert sum(1 for r in results if r[0] == "CONFLICT") == attempts - 1
    with app.app_context():
        holds = [
            p for p in EventProposal.listPending()
            if p["venue_id"] == 2 and p["requestedDate"] == FREE_DATE
        ]
        assert len(holds) == 1  


def test_model_withdraw_rejects_unknown_and_already_withdrawn(api):
    with api.application.app_context():
        p = EventProposal.submit(1, 2, "T", "d", "Academic", FREE_DATE, "10:00", "11:00", 5)
        EventProposal.withdraw(p["proposalID"], 1)
        with pytest.raises(ConflictError):
            EventProposal.withdraw(p["proposalID"], 1)


def test_admin_approve_and_reject_proposal_models(api):
    with api.application.app_context():
        p_ok = EventProposal.submit(
            1, 2, "Approved Model Test", "desc", "Academic", FREE_DATE, "10:00", "11:00", 20
        )
        res = EventProposal.approve(p_ok["proposalID"], admin_id=1, admin_user_id=1)
        assert res["proposal"]["status"] == "APPROVED"
        assert res["event"] is not None
        assert res["proposal"]["event_id"] == res["event"]["eventID"]
        with pytest.raises(ConflictError):
            EventProposal.approve(p_ok["proposalID"], admin_id=1, admin_user_id=1)

        p_rej = EventProposal.submit(
            1, 2, "Rejected Model Test", "desc", "Academic", FREE_DATE, "12:00", "13:00", 15
        )
        with pytest.raises(ValueError):
            EventProposal.reject(p_rej["proposalID"], admin_id=1, admin_user_id=1, feedback="   ")
        rejected = EventProposal.reject(
            p_rej["proposalID"], admin_id=1, admin_user_id=1, feedback="Missing logistics plan."
        )
        assert rejected["status"] == "REJECTED"
        assert rejected["adminFeedback"] == "Missing logistics plan."
        # Releasing the venue hold allows a new proposal for the same slot
        rebook = EventProposal.submit(
            1, 2, "Rebooked Slot Test", "desc", "Academic", FREE_DATE, "12:00", "13:00", 15
        )
        assert rebook["status"] == "PENDING"

def test_student_submits_valid_charter_packet_pending(api):
    _login(api, PLAIN_STUDENT)
    resp = api.post("/api/charters", json=_charter())
    assert resp.status_code == 201
    charter = resp.get_json()["charter"]
    assert charter["status"] == "PENDING"
    assert charter["founder_id"] == PLAIN_STUDENT[0]
    assert charter["advisorEmail"] == "salma.hassan@zewailcity.edu.eg"


def test_charter_name_matching_active_club_returns_409(api):
    _login(api, PLAIN_STUDENT)
    assert api.post("/api/charters", json=_charter(proposedClubName="ai club")).status_code == 409


def test_charter_name_matching_pending_charter_returns_409(api):
    _login(api, PLAIN_STUDENT)
    assert api.post("/api/charters", json=_charter()).status_code == 201
    _login(api, OFFICER_CLUB2)
    assert api.post("/api/charters", json=_charter(proposedClubName="CHESS society")).status_code == 409


@pytest.mark.parametrize(
    "override",
    [
        {"advisorEmail": "advisor@gmail.com"},
        {"advisorEmail": "not-an-email"},
        {"constitutionDocUrl": "ftp://example.org/c.pdf"},
        {"constitutionDocUrl": "just text"},
        {"category": "SPORTS"},
        {"mission": "   "},
        {"proposedClubName": ""},
        {"proposedClubName": "x" * 81},
        {"advisorName": ""},
    ],
)
def test_invalid_charter_packets_return_400(api, override):
    _login(api, PLAIN_STUDENT)
    assert api.post("/api/charters", json=_charter(**override)).status_code == 400


def test_charter_endpoints_require_a_student_session(api):
    assert api.post("/api/charters", json=_charter()).status_code == 401
    assert api.get("/api/charters/mine").status_code == 401


def test_check_name_endpoint_is_case_insensitive(api):
    assert api.get("/api/charters/check-name").status_code == 400
    assert api.get("/api/charters/check-name?name=Brand New Club").get_json()["available"] is True
    assert api.get("/api/charters/check-name?name=SCIENCE club").get_json()["available"] is False

    _login(api, PLAIN_STUDENT)
    api.post("/api/charters", json=_charter())
    assert api.get("/api/charters/check-name?name=chess society").get_json()["available"] is False


def test_my_charters_returns_only_the_founders_own_packets(api):
    _login(api, PLAIN_STUDENT)
    api.post("/api/charters", json=_charter())
    _login(api, OFFICER_CLUB2)
    api.post("/api/charters", json=_charter(proposedClubName="Debate Union"))

    mine = api.get("/api/charters/mine").get_json()["charters"]
    assert [c["proposedClubName"] for c in mine] == ["Debate Union"]
    _login(api, PLAIN_STUDENT)
    mine = api.get("/api/charters/mine").get_json()["charters"]
    assert [c["proposedClubName"] for c in mine] == ["Chess Society"]


def test_concurrent_charters_with_same_name_allow_exactly_one(api):
    app = api.application
    founders = ["202300142", "202300003", "202400002", "202401001", "202401002", "202500318"]

    def attempt(student_id):
        with app.app_context():
            try:
                ClubCharterRequest.submit(
                    student_id, "Race Club", "ARTS", "m",
                    "https://example.org/c", "Dr X", "x@zewailcity.edu.eg",
                )
                return "OK"
            except ConflictError:
                return "CONFLICT"

    with ThreadPoolExecutor(max_workers=len(founders)) as pool:
        results = list(pool.map(attempt, founders))

    assert results.count("OK") == 1
    assert results.count("CONFLICT") == len(founders) - 1


def _request_revision(app, charter_id, feedback="Please add a faculty advisor signature."):
    """Simulate the admin decision (FR-19 lives in Omar's track) directly in the DB."""
    with app.app_context():
        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE ClubCharterRequest SET status = 'REVISION_REQUESTED', feedbackNotes = ? "
                "WHERE charterID = ?",
                (feedback, charter_id),
            )
            conn.commit()
        finally:
            conn.close()


def _submit_charter(api, who=PLAIN_STUDENT, **overrides):
    _login(api, who)
    return api.post("/api/charters", json=_charter(**overrides)).get_json()["charter"]["charterID"]


def test_founder_resubmits_revision_requested_charter_resets_to_pending(api):
    charter_id = _submit_charter(api)
    _request_revision(api.application, charter_id)

    mine = api.get("/api/charters/mine").get_json()["charters"][0]
    assert mine["status"] == "REVISION_REQUESTED"
    assert "advisor" in mine["feedbackNotes"]

    resp = api.put(
        f"/api/charters/{charter_id}",
        json=_charter(proposedClubName="Chess & Strategy Society", mission="Updated mission."),
    )
    assert resp.status_code == 200
    charter = resp.get_json()["charter"]
    assert charter["status"] == "PENDING"
    assert charter["proposedClubName"] == "Chess & Strategy Society"
    assert charter["mission"] == "Updated mission."


def test_resubmit_keeping_the_same_name_is_allowed(api):
    charter_id = _submit_charter(api)
    _request_revision(api.application, charter_id)
    resp = api.put(f"/api/charters/{charter_id}", json=_charter(mission="Better mission."))
    assert resp.status_code == 200 and resp.get_json()["charter"]["status"] == "PENDING"


def test_resubmit_only_allowed_for_revision_requested_charters(api):
    charter_id = _submit_charter(api)  
    assert api.put(f"/api/charters/{charter_id}", json=_charter()).status_code == 409


def test_resubmit_is_limited_to_the_founder_and_requires_login(api):
    charter_id = _submit_charter(api)
    _request_revision(api.application, charter_id)

    _login(api, OFFICER_CLUB2)  
    assert api.put(f"/api/charters/{charter_id}", json=_charter()).status_code == 404
    assert api.put("/api/charters/9999", json=_charter()).status_code == 404

    with api.application.test_client() as anonymous:
        assert anonymous.put(f"/api/charters/{charter_id}", json=_charter()).status_code == 401


def test_resubmit_validates_payload_and_rejects_taken_names(api):
    charter_id = _submit_charter(api)
    _request_revision(api.application, charter_id)

    assert api.put(f"/api/charters/{charter_id}",
                   json=_charter(advisorEmail="x@gmail.com")).status_code == 400
    assert api.put(f"/api/charters/{charter_id}",
                   json=_charter(proposedClubName="AI Club")).status_code == 409 

    _login(api, OFFICER_CLUB2)
    api.post("/api/charters", json=_charter(proposedClubName="Debate Union"))
    _login(api, PLAIN_STUDENT)
    assert api.put(f"/api/charters/{charter_id}",
                   json=_charter(proposedClubName="debate union")).status_code == 409  


def test_reusing_a_rejected_applications_name_returns_409_not_500(api):
    """The schema keeps proposedClubName UNIQUE, so the name stays reserved."""
    charter_id = _submit_charter(api)
    with api.application.app_context():
        conn = get_db_connection()
        try:
            conn.execute("UPDATE ClubCharterRequest SET status = 'REJECTED' WHERE charterID = ?", (charter_id,))
            conn.commit()
        finally:
            conn.close()
    _login(api, OFFICER_CLUB2)
    assert api.post("/api/charters", json=_charter()).status_code == 409

@pytest.fixture
def charter_audit(monkeypatch):
    """Make sure the CHARTER_* audit actions are accepted (they ship with P5-31)."""
    monkeypatch.setattr(
        audit_log_module, "SUPPORTED_ACTION_TYPES",
        set(audit_log_module.SUPPORTED_ACTION_TYPES)
        | {"CHARTER_APPROVED", "CHARTER_REVISION_REQUESTED", "CHARTER_REJECTED"},
    )

def _admin(app):
    with app.app_context():
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT adminID, userID FROM WebsiteAdmin LIMIT 1").fetchone()
            return row["adminID"], row["userID"]
        finally:
            conn.close()

def _rows(app, sql, params=()):
    with app.app_context():
        conn = get_db_connection()
        try:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

def test_approve_creates_club_president_and_audit_atomically(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)

    with api.application.app_context():
        result = ClubCharterRequest.approve(charter_id, admin_id, admin_user, "10.0.0.1")
    club_id = result["club"]["clubID"]

    assert result["charter"]["status"] == "APPROVED"
    club = _rows(api.application, "SELECT * FROM Club WHERE clubID = ?", (club_id,))[0]
    assert club["name"] == "Chess Society" and club["recruitmentStatus"] == "CLOSED"
    assert club["facultyAdvisorName"] == "Dr. Salma Hassan"
    assert club["contactEmail"] == "salma.hassan@zewailcity.edu.eg"

    member = _rows(api.application, "SELECT * FROM Membership WHERE club_id = ?", (club_id,))
    assert len(member) == 1
    assert member[0]["student_id"] == PLAIN_STUDENT[0]
    assert (member[0]["officerRoleTitle"], member[0]["committeeAssigned"], member[0]["status"]) == (
        "President", "Executive Board", "ACTIVE")

    audit = _rows(api.application, "SELECT * FROM AuditLog WHERE actionType = 'CHARTER_APPROVED'")
    assert audit and audit[-1]["targetEntity"] == f"Club:{club_id}" and audit[-1]["user_id"] == admin_user

    assert api.get(f"/api/clubs/{club_id}/proposals").status_code == 200


def test_approve_rolls_back_everything_if_any_step_fails(api, charter_audit, monkeypatch):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)

    def boom(*args, **kwargs):
        raise RuntimeError("audit store down")

    monkeypatch.setattr(AuditLog, "record", boom)
    with api.application.app_context():
        with pytest.raises(RuntimeError):
            ClubCharterRequest.approve(charter_id, admin_id, admin_user)

    assert _rows(api.application, "SELECT 1 FROM Club WHERE name = 'Chess Society'") == []
    assert _rows(api.application,
                 "SELECT 1 FROM Membership WHERE student_id = ? AND officerRoleTitle = 'President'",
                 (PLAIN_STUDENT[0],)) == []
    status = _rows(api.application, "SELECT status FROM ClubCharterRequest WHERE charterID = ?", (charter_id,))
    assert status[0]["status"] == "PENDING"  


def test_approve_is_single_use_and_checks_existence(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)
    with api.application.app_context():
        ClubCharterRequest.approve(charter_id, admin_id, admin_user)
        with pytest.raises(ConflictError):
            ClubCharterRequest.approve(charter_id, admin_id, admin_user)
        with pytest.raises(CharterNotFoundError):
            ClubCharterRequest.approve(9999, admin_id, admin_user)


def test_approve_fails_if_the_name_was_taken_after_submission(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)
    with api.application.app_context():
        conn = get_db_connection()
        try:
            conn.execute("INSERT INTO Club (name, category, mission) VALUES ('chess society', 'ARTS', 'x')")
            conn.commit()
        finally:
            conn.close()
        with pytest.raises(ConflictError):
            ClubCharterRequest.approve(charter_id, admin_id, admin_user)

    assert _rows(api.application, "SELECT status FROM ClubCharterRequest WHERE charterID = ?",
                 (charter_id,))[0]["status"] == "PENDING"
    assert _rows(api.application, "SELECT 1 FROM Membership WHERE officerRoleTitle = 'President' "
                 "AND student_id = ? AND club_id > 4", (PLAIN_STUDENT[0],)) == []


def test_concurrent_approvals_create_exactly_one_club(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)
    app = api.application

    def attempt(_):
        with app.app_context():
            try:
                ClubCharterRequest.approve(charter_id, admin_id, admin_user)
                return "OK"
            except ConflictError:
                return "CONFLICT"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))

    assert results.count("OK") == 1 and results.count("CONFLICT") == 7
    assert len(_rows(app, "SELECT 1 FROM Club WHERE name = 'Chess Society'")) == 1
    assert len(_rows(app, "SELECT 1 FROM Membership m JOIN Club c ON c.clubID = m.club_id "
                          "WHERE c.name = 'Chess Society'")) == 1


def test_request_revision_then_founder_resubmits_end_to_end(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)
    with api.application.app_context():
        with pytest.raises(ValueError):
            ClubCharterRequest.requestRevision(charter_id, admin_id, admin_user, "   ")
        revised = ClubCharterRequest.requestRevision(
            charter_id, admin_id, admin_user, "Please attach the signed constitution.")
    assert revised["status"] == "REVISION_REQUESTED" and revised["admin_id"] == admin_id
    assert "signed constitution" in revised["feedbackNotes"]
    assert _rows(api.application, "SELECT 1 FROM AuditLog WHERE actionType = 'CHARTER_REVISION_REQUESTED'")

    mine = api.get("/api/charters/mine").get_json()["charters"][0]
    assert mine["status"] == "REVISION_REQUESTED"
    assert api.put(f"/api/charters/{charter_id}", json=_charter(mission="Signed version.")).status_code == 200
    assert api.get("/api/charters/mine").get_json()["charters"][0]["status"] == "PENDING"


def test_reject_requires_feedback_and_blocks_further_decisions(api, charter_audit):
    charter_id = _submit_charter(api)
    admin_id, admin_user = _admin(api.application)
    with api.application.app_context():
        with pytest.raises(ValueError):
            ClubCharterRequest.reject(charter_id, admin_id, admin_user, "")
        rejected = ClubCharterRequest.reject(charter_id, admin_id, admin_user, "Duplicates an existing society.")
        assert rejected["status"] == "REJECTED"
        for decide in (
            lambda: ClubCharterRequest.approve(charter_id, admin_id, admin_user),
            lambda: ClubCharterRequest.requestRevision(charter_id, admin_id, admin_user, "x"),
            lambda: ClubCharterRequest.reject(charter_id, admin_id, admin_user, "x"),
        ):
            with pytest.raises(ConflictError):
                decide()
    assert _rows(api.application, "SELECT 1 FROM AuditLog WHERE actionType = 'CHARTER_REJECTED'")
    assert _rows(api.application, "SELECT 1 FROM Club WHERE name = 'Chess Society'") == []