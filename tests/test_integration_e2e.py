"""
[B3-01] Flask app.test_client() E2E Integration Tests (Club / Content / Budget / Rating)
Owner: Ahmad Magdy (202400517)
Simple end-to-end HTTP route tests using Flask's test_client().
"""

from tests.conftest import login_as


def test_e2e_club_content_budget_and_rating_journey(client):
    # 1. Public directory & showcase (FR-09)
    res_list = client.get("/api/clubs")
    assert res_list.status_code == 200
    clubs = res_list.get_json()["clubs"]
    assert len(clubs) >= 1

    # 2. Officer logs in (Ahmad is President of club 1 in seed.sql)
    assert login_as(client, "s-ahmad.magdy@zewailcity.edu.eg", "Student@1234").status_code == 200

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

    # Officer logs a budget expense and an over-budget warning (FR-15 / Bonus)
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
            "note": "Test over-budget",
        },
    )
    assert res_over.status_code == 400
    assert "Rejected" in res_over.get_json()["error"]
    assert client.get("/api/clubs/1/budget").get_json()["summary"]["budgetBalance"] == after_exp_balance

    # Officer cannot rate their own club (403)
    assert client.post("/api/clubs/1/rate", json={"rating": 5}).status_code == 403

    # 3. Regular student joins club 1, reads announcements, asks Q&A, and rates the club
    client.post("/api/auth/logout")
    assert login_as(client, "s-mazen.mohamed@zewailcity.edu.eg", "Student@1234").status_code == 200

    # Apply to OPEN club 1 -> instant ACTIVE
    res_apply = client.post(
        "/api/clubs/1/apply",
        json={"committeePreference": "Technical", "statement": "Excited to join!"},
    )
    assert res_apply.status_code in (201, 409)  # 201 if not yet a member, 409 if already seeded

    # Enrolled member can view announcements & post Q&A
    assert client.get("/api/clubs/1/announcements").status_code == 200
    res_q = client.post("/api/clubs/1/qa", json={"questionText": "Where is the lab?"})
    assert res_q.status_code == 201
    qa_id = res_q.get_json()["question"]["qaID"]

    # Enrolled non-officer member rates the club -> 200 & reflected in /api/clubs
    res_rate = client.post("/api/clubs/1/rate", json={"rating": 4})
    assert res_rate.status_code == 200
    assert res_rate.get_json()["ratingSum"] >= 4

    clubs_after = client.get("/api/clubs").get_json()["clubs"]
    club1 = next(c for c in clubs_after if c["clubID"] == 1)
    assert club1["ratingSum"] >= 4

    # 4. Officer answers & resolves Q&A, then deletes test announcement
    client.post("/api/auth/logout")
    assert login_as(client, "s-ahmad.magdy@zewailcity.edu.eg", "Student@1234").status_code == 200
    assert client.post(f"/api/clubs/1/qa/{qa_id}/answer", json={"answerText": "Room 201."}).status_code == 200
    assert client.patch(f"/api/clubs/1/qa/{qa_id}/resolve", json={"isResolved": True}).status_code == 200
    assert client.delete(f"/api/clubs/1/announcements/{ann_id}").status_code == 200
