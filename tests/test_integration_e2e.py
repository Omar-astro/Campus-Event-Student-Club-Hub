"""
[B3-01] Flask app.test_client() E2E Integration Tests (Club / Content / Budget / Rating)
Owner: Ahmad Magdy (202400517)
End-to-end HTTP route tests using Flask's test_client() plus ClubRepository checks.
"""

from src.repositories.club_repository import ClubCharterRepository, MembershipRepository


def _login_as(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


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
