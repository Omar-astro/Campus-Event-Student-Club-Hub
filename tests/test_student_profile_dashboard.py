# ============================================================================
# Zewail Pulse — Student Profile & Dashboard Tests Template (FR-03, FR-04)
# Reference: SRS FR-03, FR-04 & SDD Table 4.1
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-41] Test Cases for Profile Updates, Avatar Validation & Dashboard Feed
# What needs to be built here:
# - test_update_profile_metadata_and_cohort_bounds (Scenario 3.1: valid bio/phone/major/cohort).
# - test_upload_valid_png_avatar_under_2mb (Scenario 3.1: saved under /uploads/avatars and DB updated).
# - test_reject_oversized_or_non_image_avatar (Scenario 3.2: > 2MB or spoofed .png rejected, prior avatar kept).
# - test_dashboard_aggregates_registrations_bookmarks_clubs_and_badges (Scenario 4.1).
# - test_clear_unread_announcement_badge (Scenario 4.2: badge resets to 0).

import io
from PIL import Image

from src.db import write_transaction


def _register_and_login(client, student_id="202401725", email="s-omar-prof@zewailcity.edu.eg"):
    resp = client.post(
        "/api/auth/register",
        json={
            "studentID": student_id,
            "fullName": "Omar Ashraf",
            "email": email,
            "password": "StrongPass!2026",
        },
    )
    assert resp.status_code == 201
    return resp.get_json()


def _make_png_bytes():
    buf = io.BytesIO()
    img = Image.new("RGB", (16, 16), color=(15, 76, 129))
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def test_update_profile_metadata_and_cohort_bounds(client):
    _register_and_login(client)

    bad_cohort = client.put(
        "/api/students/me",
        json={"cohortYear": 2015, "bio": "Invalid cohort"},
    )
    assert bad_cohort.status_code == 400

    ok = client.put(
        "/api/students/me",
        json={
            "phoneNumber": "+201001234567",
            "major": "Computer Science & AI",
            "cohortYear": 2028,
            "bio": "CSAI undergraduate building Zewail Pulse.",
        },
    )
    assert ok.status_code == 200
    student = ok.get_json()["student"]
    assert student["major"] == "Computer Science & AI"
    assert student["cohortYear"] == 2028
    assert student["phoneNumber"] == "+201001234567"


def test_upload_valid_png_avatar_under_2mb(client):
    _register_and_login(client, student_id="202400732", email="s-avatar@zewailcity.edu.eg")
    png_bytes = _make_png_bytes()

    resp = client.post(
        "/api/students/me/avatar",
        data={"avatar": (io.BytesIO(png_bytes), "profile.png")},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 200
    payload = resp.get_json()
    assert payload["profilePicture"].startswith("/uploads/avatars/")
    assert payload["student"]["profilePicture"] == payload["profilePicture"]


def test_reject_oversized_or_non_image_avatar(client):
    _register_and_login(client, student_id="202400733", email="s-badavatar@zewailcity.edu.eg")
    valid_png = _make_png_bytes()
    seed_upload = client.post(
        "/api/students/me/avatar",
        data={"avatar": (io.BytesIO(valid_png), "initial.png")},
        content_type="multipart/form-data",
    )
    assert seed_upload.status_code == 200
    initial_path = seed_upload.get_json()["profilePicture"]

    spoofed = client.post(
        "/api/students/me/avatar",
        data={"avatar": (io.BytesIO(b"not-actually-a-png"), "fake.png")},
        content_type="multipart/form-data",
    )
    assert spoofed.status_code == 400

    oversized = client.post(
        "/api/students/me/avatar",
        data={"avatar": (io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * (2 * 1024 * 1024 + 50)), "huge.png")},
        content_type="multipart/form-data",
    )
    assert oversized.status_code in (400, 413)

    profile = client.get("/api/students/me").get_json()["student"]
    assert profile["profilePicture"] == initial_path


def test_dashboard_aggregates_registrations_bookmarks_clubs_and_badges(client):
    _register_and_login(client, student_id="202400734", email="s-dash@zewailcity.edu.eg")

    with write_transaction() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Club (
                clubID INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                logo TEXT,
                recruitmentStatus TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Membership (
                membershipID INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                club_id INTEGER NOT NULL,
                officerRoleTitle TEXT,
                committeeAssigned TEXT,
                status TEXT NOT NULL,
                joinDate TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Announcement (
                announcementID INTEGER PRIMARY KEY AUTOINCREMENT,
                club_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                publishDate TEXT DEFAULT CURRENT_TIMESTAMP,
                isPinned INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO Club (clubID, name, category, recruitmentStatus) VALUES (1, 'Tech Club', 'ENGINEERING', 'OPEN')"
        )
        conn.execute(
            "INSERT INTO Membership (student_id, club_id, status) VALUES ('202400734', 1, 'ACTIVE')"
        )
        conn.execute(
            """
            INSERT INTO Announcement (club_id, title, content, isPinned)
            VALUES (1, 'Welcome Orientation', 'Join us!', 0)
            """
        )

    resp = client.get("/api/students/me/dashboard")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "active_registrations" in data
    assert "bookmarked_events" in data
    assert "club_memberships" in data
    assert data["unread_announcements"]["count"] >= 1


def test_clear_unread_announcement_badge(client):
    _register_and_login(client, student_id="202400735", email="s-badge@zewailcity.edu.eg")

    with write_transaction() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Club (
                clubID INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                logo TEXT,
                recruitmentStatus TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Membership (
                membershipID INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                club_id INTEGER NOT NULL,
                officerRoleTitle TEXT,
                committeeAssigned TEXT,
                status TEXT NOT NULL,
                joinDate TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS Announcement (
                announcementID INTEGER PRIMARY KEY AUTOINCREMENT,
                club_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT,
                publishDate TEXT DEFAULT CURRENT_TIMESTAMP,
                isPinned INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            "INSERT OR IGNORE INTO Club (clubID, name, category, recruitmentStatus) VALUES (1, 'Tech Club', 'ENGINEERING', 'OPEN')"
        )
        conn.execute(
            "INSERT INTO Membership (student_id, club_id, status) VALUES ('202400735', 1, 'ACTIVE')"
        )
        conn.execute(
            """
            INSERT INTO Announcement (club_id, title, content, isPinned)
            VALUES (1, 'Club Townhall', 'Townhall this week!', 0)
            """
        )

    before = client.get("/api/students/me/dashboard").get_json()
    assert before["unread_announcements"]["count"] >= 1

    clear_resp = client.post(
        "/api/students/me/badges/clear",
        json={"type": "announcements"},
    )
    assert clear_resp.status_code == 200
    assert clear_resp.get_json()["unread_announcements_count"] == 0

    after = client.get("/api/students/me/dashboard").get_json()
    assert after["unread_announcements"]["count"] == 0
