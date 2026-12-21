"""
=========================================================================
[B2-05] BONUS 2 (+1.0 Grade): Automated Tests for SRS v2.0 (FR-21..FR-25)
- FR-25 (Omar Ashraf): Tests 8–10 + RBAC/validation checks implemented below.
- FR-21..FR-24 (Abdelrahman & Ahmad): Placeholder specs preserved below.
=========================================================================
Planned Test Cases for Teammates (FR-21..FR-24):
1. FR-21: Student joins waitlist on full event -> receives queue position #1; duplicate join -> 409.
2. FR-21: Registered attendee withdraws -> waitlisted student #1 is auto-promoted to REGISTERED
          with valid ZP-XXXX-XXXX ticketCode & promotion email dispatched.
3. FR-22: Checked-in attendee submits 5-star review -> 201 & avgRating computed accurately.
4. FR-22: Non-attendee or duplicate reviewer rejected (403/409); invalid rating (0 or 6) -> 400.
5. FR-23: Officer PUT /api/clubs/<id>/proposals/<pid> edits a PENDING proposal without self-conflict.
6. FR-23: Officer resubmits a REJECTED proposal -> status resets to PENDING & adminFeedback clears;
          editing an APPROVED proposal -> 409 Conflict.
7. FR-24: Budget analytics aggregates expenses by category and sets belowThresholdAlert=True when
          derived balance drops below configured threshold.
=========================================================================
"""

from src.db import write_transaction


def _register_and_login_student(client, *, student_id, full_name, email, major):
    res = client.post(
        "/api/auth/register",
        json={
            "studentID": student_id,
            "fullName": full_name,
            "email": email,
            "password": "StrongPass!2026",
        },
    )
    assert res.status_code == 201
    if major:
        prof = client.put("/api/students/me", json={"major": major})
        assert prof.status_code == 200
    return res.get_json()


def _seed_recommendation_test_events(app):
    """Insert 3 open approved events inside app's isolated DB to test FR-25 strategies."""
    with app.app_context(), write_transaction() as conn:
        venue = conn.execute("SELECT venueID FROM Venue LIMIT 1").fetchone()
        venue_id = venue["venueID"]

        clubs = conn.execute("SELECT clubID, name FROM Club ORDER BY clubID ASC LIMIT 2").fetchall()
        club_one_id = clubs[0]["clubID"]
        club_two_id = clubs[1]["clubID"]

        students = conn.execute("SELECT studentID FROM Student ORDER BY studentID ASC LIMIT 5").fetchall()

        # Event A: Rare major ('Aerospace') match so seed.sql CSAI events never tie with it
        ev_major = conn.execute(
            """
            INSERT INTO Event (
                club_id, venue_id, title, description, category, majorFocus,
                eventDate, startTime, endTime, capacity, approvalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
            """,
            (
                club_one_id,
                venue_id,
                "Deep Learning in Aerospace",
                "Flight control lab",
                "Workshop",
                "Aerospace",
                "2099-10-01",
                "10:00",
                "12:00",
                20,
            ),
        ).lastrowid

        # Event B: Bio major focus, hosted by dedicated brand-new club (no seed tie!)
        brand_new_club_id = conn.execute(
            """
            INSERT INTO Club (name, category, mission, vision, recruitmentStatus)
            VALUES ('SynthBio Society', 'SCIENCE', 'Biotech club', 'Genomics', 'OPEN')
            """
        ).lastrowid

        ev_club = conn.execute(
            """
            INSERT INTO Event (
                club_id, venue_id, title, description, category, majorFocus,
                eventDate, startTime, endTime, capacity, approvalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
            """,
            (
                brand_new_club_id,
                venue_id,
                "Bioinformatics Colloquium",
                "Genomics talk",
                "Seminar",
                "BMS",
                "2099-10-02",
                "12:00",
                "14:00",
                30,
            ),
        ).lastrowid

        # Event C: Open event with highest fill ratio (4 of 5 = 80%, higher than any seed event)
        ev_popular = conn.execute(
            """
            INSERT INTO Event (
                club_id, venue_id, title, description, category, majorFocus,
                eventDate, startTime, endTime, capacity, approvalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
            """,
            (
                club_one_id,
                venue_id,
                "Quantum Computing Hackathon",
                "Qubits showcase",
                "Competition",
                "Physics",
                "2099-10-03",
                "14:00",
                "18:00",
                5,
            ),
        ).lastrowid

        for idx, stu in enumerate(students[:4], start=1):
            conn.execute(
                """
                INSERT INTO EventRegistration (
                    student_id, event_id, ticketCode, status, attendanceStatus, registrationDate
                ) VALUES (?, ?, ?, 'REGISTERED', 'ABSENT', '2026-12-19T12:00:00Z')
                """,
                (stu["studentID"], ev_popular, f"ZP-999{idx}-888{idx}"),
            )

        return {
            "ev_major": ev_major,
            "ev_club": ev_club,
            "ev_popular": ev_popular,
            "club_two_id": club_two_id,
            "brand_new_club_id": brand_new_club_id,
        }


def test_fr25_recommendations_requires_student_and_validates_strategy(client):
    unauth = client.get("/api/events/recommendations")
    assert unauth.status_code == 401

    _register_and_login_student(
        client,
        student_id="202491001",
        full_name="Strategy Student",
        email="strategy_val@zewailcity.edu.eg",
        major="CSAI",
    )

    bad = client.get("/api/events/recommendations?strategy=unknown_mode")
    assert bad.status_code == 400
    assert "Unknown recommendation strategy" in bad.get_json()["error"]


def test_fr25_major_match_strategy_ranks_student_major_events_first(client):
    ids = _seed_recommendation_test_events(client.application)
    _register_and_login_student(
        client,
        student_id="202491002",
        full_name="Aerospace Student",
        email="aero_rec@zewailcity.edu.eg",
        major="Aerospace",
    )

    res = client.get("/api/events/recommendations?strategy=major&limit=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["strategy"] == "major"
    assert data["recommendations"][0]["eventID"] == ids["ev_major"]
    assert "Aerospace" in data["recommendations"][0]["recommendationReason"]


def test_fr25_club_affinity_strategy_prioritizes_active_club_events(client):
    ids = _seed_recommendation_test_events(client.application)
    _register_and_login_student(
        client,
        student_id="202491003",
        full_name="Club Member",
        email="club_rec@zewailcity.edu.eg",
        major="CSAI",
    )

    with client.application.app_context(), write_transaction() as conn:
        conn.execute(
            """
            INSERT INTO Membership (student_id, club_id, status, joinDate)
            VALUES ('202491003', ?, 'ACTIVE', '2026-01-10')
            """,
            (ids["brand_new_club_id"],),
        )

    res = client.get("/api/events/recommendations?strategy=club&limit=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["strategy"] == "club"
    assert data["recommendations"][0]["eventID"] == ids["ev_club"]
    assert "club" in data["recommendations"][0]["recommendationReason"].lower()


def test_fr25_popularity_strategy_ranks_highest_fill_ratio_open_events_first(client):
    ids = _seed_recommendation_test_events(client.application)
    _register_and_login_student(
        client,
        student_id="202491004",
        full_name="Trend Seeker",
        email="pop_rec@zewailcity.edu.eg",
        major="Nano",
    )

    res = client.get("/api/events/recommendations?strategy=popularity&limit=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["strategy"] == "popularity"
    assert data["recommendations"][0]["eventID"] == ids["ev_popular"]
    assert "Trending:" in data["recommendations"][0]["recommendationReason"]


def test_fr21_waitlist_fifo_promotion_and_email(client):
    from src.services.email_service import EmailService

    app = client.application
    with app.app_context(), write_transaction() as conn:
        venue_id = conn.execute("SELECT venueID FROM Venue LIMIT 1").fetchone()["venueID"]
        event_id = conn.execute(
            "INSERT INTO Event (venue_id, title, eventDate, startTime, endTime, capacity, "
            "approvalStatus) VALUES (?, 'Full Talk', '2030-01-01', '10:00', '11:00', 1, 'APPROVED')",
            (venue_id,),
        ).lastrowid

    emails = [f"s-wait{n}@zewailcity.edu.eg" for n in range(3)]
    clients = [app.test_client() for _ in emails]
    for n, (api, email) in enumerate(zip(clients, emails)):
        _register_and_login_student(
            api, student_id=f"20269900{n}", full_name=f"Waiter {n}", email=email, major=None)
        res = api.post("/api/auth/login", json={"email": email, "password": "StrongPass!2026"})
        assert res.status_code == 200
    first, second, third = clients
    url = f"/api/events/{event_id}/waitlist"
    register = f"/api/events/{event_id}/register"

    assert second.post(url).status_code == 409  
    assert first.post(register).status_code == 201
    assert first.post(url).status_code == 409 
    assert second.post(url).get_json() == {"position": 1}
    assert third.post(url).get_json() == {"position": 2}
    assert second.post(url).status_code == 409  

    with app.app_context():
        outbox = EmailService.get_adapter().outbox
        outbox.clear()
    res = first.delete(register)
    assert res.status_code == 200
    assert res.get_json()["remainingSeats"] == 0
    assert "promoted" not in res.get_json()

    assert second.post(register).status_code == 409  
    assert [mail["to"] for mail in outbox] == [emails[1]]
    assert "ZP-" in outbox[0]["body"]
    assert third.get(url).get_json() == {"position": 1}
    assert third.get(f"{url}/me").get_json() == {"position": 1}
    assert third.delete(url).status_code == 200
    assert third.delete(url).status_code == 409
    assert second.delete(register).get_json()["remainingSeats"] == 1
    assert client.application.test_client().post(url).status_code == 401


def test_fr23_edit_and_resubmit_proposal(client):
    res = client.post("/api/auth/login", json={
        "email": "s-abdelrahman.rabee@zewailcity.edu.eg", "password": "Student@1234"})
    assert res.status_code == 200
    with client.application.app_context(), write_transaction() as conn:
        club_id = conn.execute(
            "SELECT m.club_id FROM Membership m JOIN Student s ON s.studentID = m.student_id "
            "JOIN User u ON u.userID = s.userID WHERE u.email = ? AND m.status = 'ACTIVE' "
            "AND TRIM(COALESCE(m.officerRoleTitle, '')) <> ''",
            ("s-abdelrahman.rabee@zewailcity.edu.eg",),
        ).fetchone()["club_id"]
        venue_id = conn.execute("SELECT venueID FROM Venue LIMIT 1").fetchone()["venueID"]

    base = f"/api/clubs/{club_id}/proposals"
    body = {"venue_id": venue_id, "title": "Draft", "requestedDate": "2030-02-01",
            "startTime": "10:00", "endTime": "12:00", "expectedAttendance": 5}
    first = client.post(base, json=body).get_json()["proposal"]["proposalID"]
    client.post(base, json={**body, "startTime": "14:00", "endTime": "15:00"})

    
    res = client.put(f"{base}/{first}", json={"title": "Edited", "startTime": "11:00"})
    assert res.status_code == 200
    assert res.get_json()["proposal"]["title"] == "Edited"
    
    res = client.put(f"{base}/{first}", json={"startTime": "14:00", "endTime": "15:00"})
    assert res.status_code == 409 and res.get_json()["suggestedSlots"]

    next_days = client.post(
        "/api/proposals/check-conflict",
        json={
            **body,
            "startTime": "14:00",
            "endTime": "15:00",
            "suggestionStrategy": "same_time_next_days",
            "excludeProposalId": first,
        },
    )
    assert next_days.status_code == 200
    assert next_days.get_json()["available"] is False
    assert next_days.get_json()["suggestedSlots"][0]["date"] == "2030-02-02"

    with client.application.app_context(), write_transaction() as conn:
        conn.execute("UPDATE EventProposal SET status = 'REJECTED', adminFeedback = 'no' "
                     "WHERE proposalID = ?", (first,))
    proposal = client.put(f"{base}/{first}", json={}).get_json()["proposal"]
    assert proposal["status"] == "PENDING" and proposal["adminFeedback"] is None
    revisions = client.get(f"{base}/{first}/revisions").get_json()["revisions"]
    assert [r["revisionNo"] for r in revisions] == [1, 2]
    assert revisions[1]["adminFeedbackAtTime"] == "no"

    assert client.delete(f"{base}/{first}").status_code == 200
    assert client.put(f"{base}/{first}", json={}).get_json()["proposal"]["status"] == "PENDING"
    assert client.put(f"{base}/999999", json={}).status_code == 404
    with client.application.app_context(), write_transaction() as conn:
        conn.execute("UPDATE EventProposal SET status = 'APPROVED' WHERE proposalID = ?", (first,))
    assert client.put(f"{base}/{first}", json={}).status_code == 409
