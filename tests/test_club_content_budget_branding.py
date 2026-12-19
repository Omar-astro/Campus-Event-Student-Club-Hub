"""Automated API tests for FR-13 (Announcements & Budget Ledger), FR-14 (Q&A), and FR-15 (Branding & Recruitment)."""

import io
from PIL import Image


def _login(client, email, password="Student@1234"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.get_json()
    return res


def _make_png_bytes():
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(11, 37, 69)).save(buf, format="PNG")
    buf.seek(0)
    return buf


def test_announcements_pinned_ordering_validation_and_rbac(client):
    """FR-13: Officers publish/pin/delete announcements; pinned items sort first; RBAC & validation enforced."""
    # Non-member cannot read announcements (403)
    _login(client, "s-mazen.mohamed@zewailcity.edu.eg")
    assert client.get("/api/clubs/1/announcements").status_code == 403

    # Active non-officer member can read (200) but cannot publish (403)
    _login(client, "202401001@zewailcity.edu.eg")
    assert client.get("/api/clubs/1/announcements").status_code == 200
    assert client.post(
        "/api/clubs/1/announcements",
        json={"title": "Unauthorized", "content": "Should fail"},
    ).status_code == 403

    # Club officer publishes normal and pinned announcements
    _login(client, "ahmed@zewailcity.edu.eg")
    assert client.post("/api/clubs/1/announcements", json={"title": "", "content": "Body"}).status_code == 400
    assert client.post("/api/clubs/1/announcements", json={"title": "Title", "content": "   "}).status_code == 400

    normal_res = client.post(
        "/api/clubs/1/announcements",
        json={"title": "Regular Meeting", "content": "Sunday 2 PM in Hall B.", "isPinned": False},
    )
    assert normal_res.status_code == 201
    normal_id = normal_res.get_json()["announcement"]["announcementID"]

    pinned_res = client.post(
        "/api/clubs/1/announcements",
        json={"title": "Urgent Hackathon Notice", "content": "Submit teams tonight.", "isPinned": True},
    )
    assert pinned_res.status_code == 201
    pinned_id = pinned_res.get_json()["announcement"]["announcementID"]

    items = client.get("/api/clubs/1/announcements").get_json()["announcements"]
    ids = [a["announcementID"] for a in items]
    assert ids.index(pinned_id) < ids.index(normal_id)

    # Pin toggle moves normal notice to pinned group, then delete removes it
    pin_toggle = client.patch(
        f"/api/clubs/1/announcements/{normal_id}/pin",
        json={"isPinned": True},
    )
    assert pin_toggle.status_code == 200
    assert pin_toggle.get_json()["announcement"]["isPinned"] == 1

    del_res = client.delete(f"/api/clubs/1/announcements/{normal_id}")
    assert del_res.status_code == 200
    remaining_ids = [a["announcementID"] for a in client.get("/api/clubs/1/announcements").get_json()["announcements"]]
    assert normal_id not in remaining_ids


def test_budget_ledger_derived_balance_warning_and_rbac(client):
    """FR-13: Budget entries dynamically derive balance, flag overspending warnings, and block non-officers."""
    # Non-officer student is blocked (403)
    _login(client, "202401001@zewailcity.edu.eg")
    assert client.get("/api/clubs/1/budget").status_code == 403
    assert client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": 50, "allocation": "Event Supplies"},
    ).status_code == 403

    # Treasurer / officer accesses and updates ledger
    _login(client, "s-ahmad.magdy@zewailcity.edu.eg")
    before = client.get("/api/clubs/1/budget/balance").get_json()["summary"]

    # Reject non-positive amount (400)
    assert client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": 0, "allocation": "Event Supplies"},
    ).status_code == 400
    assert client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": -25, "allocation": "Event Supplies"},
    ).status_code == 400

    # Add allocation
    alloc_res = client.post(
        "/api/clubs/1/budget",
        json={"entryType": "ALLOCATION", "amount": 1000.0, "allocation": "Sponsorship / Grant", "note": "Spring grant"},
    )
    assert alloc_res.status_code == 201
    alloc_data = alloc_res.get_json()
    assert alloc_data["budgetWarning"] is False
    assert alloc_data["summary"]["budgetBalance"] == round(before["budgetBalance"] + 1000.0, 2)

    # Add expense exceeding current balance -> logged with budgetWarning=True
    huge_amount = alloc_data["summary"]["budgetBalance"] + 500.0
    exp_res = client.post(
        "/api/clubs/1/budget",
        json={"entryType": "EXPENSE", "amount": huge_amount, "allocation": "Equipment & Hardware"},
    )
    assert exp_res.status_code == 201
    exp_data = exp_res.get_json()
    assert exp_data["budgetWarning"] is True
    assert exp_data["summary"]["budgetBalance"] == round(-500.0, 2)

    # Delete the expense restores balance
    entry_id = exp_data["entry"]["entryID"]
    del_res = client.delete(f"/api/clubs/1/budget/{entry_id}")
    assert del_res.status_code == 200
    assert del_res.get_json()["summary"]["budgetBalance"] == alloc_data["summary"]["budgetBalance"]


def test_qa_forum_ask_answer_and_resolve_workflow(client):
    """FR-14: Enrolled students ask questions; officers reply & resolve; unanswered threads cannot be resolved."""
    # Non-member cannot post or view Q&A
    _login(client, "s-mazen.mohamed@zewailcity.edu.eg")
    assert client.get("/api/clubs/1/qa").status_code == 403
    assert client.post("/api/clubs/1/qa", json={"questionText": "Can non-members post?"}).status_code == 403

    # Active member asks a question
    _login(client, "202401001@zewailcity.edu.eg")
    ask_res = client.post("/api/clubs/1/qa", json={"questionText": "Do we need laptops for the workshop?"})
    assert ask_res.status_code == 201
    qa = ask_res.get_json()["question"]
    qa_id = qa["qaID"]
    assert qa["isResolved"] == 0

    # Officer cannot resolve before answering (400)
    _login(client, "ahmed@zewailcity.edu.eg")
    assert client.patch(f"/api/clubs/1/qa/{qa_id}/resolve", json={"isResolved": True}).status_code == 400

    # Officer posts authoritative answer
    ans_res = client.post(
        f"/api/clubs/1/qa/{qa_id}/answer",
        json={"answerText": "Yes, please bring a laptop with Python 3.11+ installed."},
    )
    assert ans_res.status_code == 200
    answered = ans_res.get_json()["question"]
    assert answered["officer_id"] == "202400001"
    assert answered["answeredDate"] is not None

    # Officer marks thread resolved and archive filter reflects it
    res_toggle = client.patch(f"/api/clubs/1/qa/{qa_id}/resolve", json={"isResolved": True})
    assert res_toggle.status_code == 200
    assert res_toggle.get_json()["question"]["isResolved"] == 1

    resolved_ids = [q["qaID"] for q in client.get("/api/clubs/1/qa?resolved=true").get_json()["questions"]]
    active_ids = [q["qaID"] for q in client.get("/api/clubs/1/qa?resolved=false").get_json()["questions"]]
    assert qa_id in resolved_ids
    assert qa_id not in active_ids


def test_showcase_branding_banner_upload_and_recruitment_toggle(client):
    """FR-15: Officers update mission/vision/schedule, upload valid <2MB PNG banner, and toggle recruitment."""
    _login(client, "ahmed@zewailcity.edu.eg")

    # Update showcase metadata
    upd_res = client.put(
        "/api/clubs/1/showcase",
        json={
            "mission": "Advance applied AI research at Zewail City.",
            "vision": "Every student builds one deployed project per year.",
            "meetingSchedule": "Tuesdays 4:00 PM   Hall C",
            "contactEmail": "ai-board@zewailcity.edu.eg",
        },
    )
    assert upd_res.status_code == 200
    showcase = client.get("/api/clubs/1").get_json()["club"]
    assert showcase["mission"] == "Advance applied AI research at Zewail City."
    assert showcase["contactEmail"] == "ai-board@zewailcity.edu.eg"

    # Valid <2MB PNG banner upload succeeds
    ok_banner = client.post(
        "/api/clubs/1/banner",
        data={"banner": (_make_png_bytes(), "banner.png")},
        content_type="multipart/form-data",
    )
    assert ok_banner.status_code == 200
    assert ok_banner.get_json()["bannerImage"].startswith("/uploads/banners/club_1_")

    # Invalid file bytes rejected (400)
    bad_banner = client.post(
        "/api/clubs/1/banner",
        data={"banner": (io.BytesIO(b"not-a-real-image"), "fake.png")},
        content_type="multipart/form-data",
    )
    assert bad_banner.status_code == 400

    # Oversized >2MB file rejected (400/413)
    big_banner = client.post(
        "/api/clubs/1/banner",
        data={"banner": (io.BytesIO(b"0" * (2 * 1024 * 1024 + 16)), "huge.png")},
        content_type="multipart/form-data",
    )
    assert big_banner.status_code in (400, 413)

    # Toggle recruitment OPEN -> CLOSED blocks new student applications (403)
    rec_res = client.patch("/api/clubs/1/recruitment", json={"recruitmentStatus": "CLOSED"})
    assert rec_res.status_code == 200
    assert rec_res.get_json()["club"]["recruitmentStatus"] == "CLOSED"

    _login(client, "s-mazen.mohamed@zewailcity.edu.eg")
    apply_res = client.post(
        "/api/clubs/1/apply",
        json={"committeePreference": "Technical", "statement": "Excited to join!"},
    )
    assert apply_res.status_code == 403
