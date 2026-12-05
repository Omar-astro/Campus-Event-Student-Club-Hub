from concurrent.futures import ThreadPoolExecutor
from src.controllers.event_controller import sendDueReminders
from src.models.event import Event
from src.models.event_registration import EventFullError, EventRegistration
from src.services.email_service import EmailService

OFFICER_CLUB1_EMAIL = "202400911@zewailcity.edu.eg"
OFFICER_CLUB1_ID = "202400911"
SECOND_STUDENT_EMAIL = "202400725@zewailcity.edu.eg"
SECOND_STUDENT_ID = "202400725"
MEMBER_STUDENT_EMAIL = "202401001@zewailcity.edu.eg"
MEMBER_STUDENT_ID = "202401001"
DEFAULT_SEED_PASSWORD = "Password123!"

def _set_student_session(client, student_id: str, email: str, user_id: int = 1) -> None:
    """Populate Flask session directly for unit/integration test isolation."""
    with client.session_transaction() as sess:
        sess["userID"] = user_id
        sess["studentID"] = student_id
        sess["email"] = email
        sess["role"] = "STUDENT"

def test_event_board_search_and_multi_tag_filters(client):
    """Scenarios 5.1 & 5.2: Filter approved events by category, major, keyword, and openness."""
    resp = client.get("/api/events?category=Academic&major=Computer%20Science%20%26%20AI")
    assert resp.status_code == 200
    data = resp.get_json()
    titles = [ev["title"] for ev in data["events"]]
    assert "Autonomous Robotics & ROS2 Bootcamp" in titles

    search_resp = client.get("/api/events?q=Quantum&only_open=true")
    assert search_resp.status_code == 200
    search_titles = [ev["title"] for ev in search_resp.get_json()["events"]]
    assert "Quantum Algorithms Hands-On Lab" in search_titles

def test_event_details_derived_capacity_and_official_host_display(client):
    """Scenarios 6.1 & 6.3: Derived capacity matches active count and club_id=NULL maps to University Admin."""
    resp = client.get("/api/events/2")
    assert resp.status_code == 200
    ev = resp.get_json()
    assert ev["club_id"] is None
    assert ev["hostName"] == "University Administration"
    assert ev["registeredCount"] == 1
    assert ev["availableSeats"] == ev["capacity"] - 1
    assert ev["capacityStatus"] == "Open"

def test_register_issues_unique_ticket_and_last_seat_triggers_full(client):
    """Scenarios 6.2 & 7.1: Last seat returns 201 + ticketCode; next booking returns 409 Event Full."""
    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)
    first_resp = client.post("/api/events/3/register")
    assert first_resp.status_code == 201
    first_data = first_resp.get_json()
    assert first_data["ticketCode"].startswith("ZP-")
    assert first_data["remainingSeats"] == 0

    _set_student_session(client, SECOND_STUDENT_ID, SECOND_STUDENT_EMAIL, user_id=3)
    second_resp = client.post("/api/events/3/register")
    assert second_resp.status_code == 409
    assert "Event Full" in second_resp.get_json()["error"]

def test_concurrent_last_seat_registration_prevents_overbooking(client):
    """NFR-5: Concurrent attempts for the final seat allow exactly 1 winner and reject the rest."""
    candidate_students = [
        "202400911",
        "202400725",
        "202401001",
    ]
    app = client.application

    def attempt_booking(student_id: str):
        with app.app_context():
            try:
                reg = EventRegistration.create(student_id, 3)
                return ("OK", reg["ticketCode"])
            except EventFullError:
                return ("FULL", None)

    with ThreadPoolExecutor(max_workers=len(candidate_students)) as pool:
        results = list(pool.map(attempt_booking, candidate_students))

    successes = [res for res in results if res[0] == "OK"]
    full_errors = [res for res in results if res[0] == "FULL"]

    assert len(successes) == 1
    assert len(full_errors) == len(candidate_students) - 1
    with app.app_context():
        assert Event.getAvailableCapacity(3) == 0

def test_withdraw_registration_restores_available_seat(client):
    """Scenario 7.2: Cancelling registration immediately restores available capacity."""
    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)
    reg_resp = client.post("/api/events/3/register")
    assert reg_resp.status_code == 201
    assert reg_resp.get_json()["remainingSeats"] == 0

    del_resp = client.delete("/api/events/3/register")
    assert del_resp.status_code == 200
    assert del_resp.get_json()["remainingSeats"] == 1

    _set_student_session(client, SECOND_STUDENT_ID, SECOND_STUDENT_EMAIL, user_id=3)
    rebook_resp = client.post("/api/events/3/register")
    assert rebook_resp.status_code == 201

def test_officer_attendance_checkin_toggles_present(client):
    """Scenario 7.3: Non-officer gets 403; active host club officer can mark attendee PRESENT."""
    _set_student_session(client, MEMBER_STUDENT_ID, MEMBER_STUDENT_EMAIL, user_id=4)
    forbidden_resp = client.get("/api/events/1/roster")
    assert forbidden_resp.status_code == 403

    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)
    roster_resp = client.get("/api/events/1/roster")
    assert roster_resp.status_code == 200
    roster = roster_resp.get_json()["roster"]
    assert len(roster) >= 1
    target_reg_id = roster[0]["registrationID"]

    patch_resp = client.patch(
        f"/api/events/1/roster/{target_reg_id}",
        json={"attendanceStatus": "PRESENT"},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.get_json()["registration"]
    assert updated["attendanceStatus"] == "PRESENT"
    assert updated["checkedInAt"] is not None

def test_bookmark_toggle_and_24h_reminder_deduplication(client, monkeypatch):
    """Scenarios 8.1 & 8.2: Bookmark toggles cleanly and 24h reminders are not duplicated."""
    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)

    toggle_on = client.post("/api/events/1/bookmark")
    assert toggle_on.status_code == 200
    assert toggle_on.get_json()["bookmarked"] is True

    toggle_off = client.post("/api/events/1/bookmark")
    assert toggle_off.status_code == 200
    assert toggle_off.get_json()["bookmarked"] is False

    sent_emails = []

    def fake_send_reminder(to_email, event_dict):
        sent_emails.append((to_email, event_dict["eventID"]))

    monkeypatch.setattr(EmailService, "send_event_reminder_email", staticmethod(fake_send_reminder))

    first_run = sendDueReminders()
    assert first_run["eventsProcessed"] >= 1
    first_bookmarker_hits = [e for e in sent_emails if e[0] == "202401002@zewailcity.edu.eg" and e[1] == 4]
    assert len(first_bookmarker_hits) == 1

    sent_emails.clear()
    sendDueReminders()
    second_bookmarker_hits = [e for e in sent_emails if e[0] == "202401002@zewailcity.edu.eg" and e[1] == 4]
    assert len(second_bookmarker_hits) == 0

def test_unauthenticated_and_duplicate_registration_rejected(client):
    """Unauthenticated booking returns 401; duplicate booking by same student returns 409."""
    anon_resp = client.post("/api/events/1/register")
    assert anon_resp.status_code == 401

    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)
    first = client.post("/api/events/1/register")
    assert first.status_code == 201

    dup = client.post("/api/events/1/register")
    assert dup.status_code == 409
    assert "Already registered" in dup.get_json()["error"]

def test_invalid_attendance_status_returns_400(client):
    """Officer check-in rejects attendanceStatus outside PRESENT/ABSENT with 400."""
    _set_student_session(client, OFFICER_CLUB1_ID, OFFICER_CLUB1_EMAIL, user_id=2)
    roster = client.get("/api/events/1/roster").get_json()["roster"]
    target_reg_id = roster[0]["registrationID"]

    bad_resp = client.patch(
        f"/api/events/1/roster/{target_reg_id}",
        json={"attendanceStatus": "LATE"},
    )
    assert bad_resp.status_code == 400