# ============================================================================
# Zewail Pulse — Student Domain Model Template (FR-01, FR-03, FR-04)
# Reference: SDD Figure 4.2, Table 4.1 & Section 4.4.3 (Table: Student)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-18] Student Profile Persistence & Avatar Validation (FR-03)
# What needs to be built here:
# - Define class Student with attributes: studentID (9 chars '202XXXXXX'), userID, fullName,
#   phoneNumber, major, cohortYear (2020-2030), bio (max 500 chars), profilePicture.
# - getByUserId(user_id) and getByStudentId(student_id).
# - updateProfile(student_id, phone_number, major, cohort_year, bio): validate cohortYear in 2020..2030,
#   bio length <= 500, phoneNumber format/length <= 15, and persist to Student table.
# - validateAvatar(file_stream, filename, max_bytes=2*1024*1024): inspect magic bytes / Pillow Image.verify()
#   to strictly accept JPEG/PNG only (reject spoofed extensions or > 2MB files per Scenario 3.2),
#   sanitize output filename, and return validated image metadata.
# - updateProfilePicture(student_id, relative_path): store avatar path in Student.profilePicture.

import io
import os
import re
import sqlite3
from PIL import Image, UnidentifiedImageError

from src.db import get_db_connection, write_transaction

_PHONE_RE = re.compile(r"^[+\d][\d\s\-()]{5,14}$")
_SAFE_STEM_RE = re.compile(r"[^a-zA-Z0-9_-]+")


class StudentDomainError(ValueError):
    pass


def _safe_query(conn, sql, params=()):
    try:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.OperationalError:
        return []


class Student:
    def __init__(
        self,
        studentID=None,
        userID=None,
        fullName=None,
        phoneNumber=None,
        major=None,
        cohortYear=None,
        bio=None,
        profilePicture=None,
    ):
        self.studentID = studentID
        self.userID = userID
        self.fullName = fullName
        self.phoneNumber = phoneNumber
        self.major = major
        self.cohortYear = cohortYear
        self.bio = bio
        self.profilePicture = profilePicture

    def to_dict(self):
        return {
            "studentID": self.studentID,
            "userID": self.userID,
            "fullName": self.fullName,
            "phoneNumber": self.phoneNumber,
            "major": self.major,
            "cohortYear": self.cohortYear,
            "bio": self.bio,
            "profilePicture": self.profilePicture,
        }

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(**dict(row))

    @classmethod
    def getByUserId(cls, user_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM Student WHERE userID = ?",
                (user_id,),
            ).fetchone()
            return cls.from_row(row)
        finally:
            conn.close()

    @classmethod
    def getByStudentId(cls, student_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM Student WHERE studentID = ?",
                (student_id,),
            ).fetchone()
            return cls.from_row(row)
        finally:
            conn.close()

    @classmethod
    def updateProfile(cls, student_id, phone_number=None, major=None, cohort_year=None, bio=None):
        clean_phone = None
        if phone_number is not None and str(phone_number).strip():
            clean_phone = str(phone_number).strip()
            if len(clean_phone) > 15 or not _PHONE_RE.match(clean_phone):
                raise StudentDomainError("Phone number must be valid and at most 15 characters.")

        clean_major = None
        if major is not None and str(major).strip():
            clean_major = str(major).strip()
            if len(clean_major) > 50:
                raise StudentDomainError("Major must be at most 50 characters.")

        clean_cohort = None
        if cohort_year is not None and str(cohort_year).strip() != "":
            try:
                clean_cohort = int(cohort_year)
            except (TypeError, ValueError) as exc:
                raise StudentDomainError("Cohort year must be an integer between 2020 and 2030.") from exc
            if clean_cohort < 2020 or clean_cohort > 2030:
                raise StudentDomainError("Cohort year must be between 2020 and 2030.")

        clean_bio = None
        if bio is not None:
            if not isinstance(bio, str):
                raise StudentDomainError("Bio must be text.")
            if len(bio) > 500:
                raise StudentDomainError("Bio must be at most 500 characters.")
            clean_bio = bio

        with write_transaction() as conn:
            conn.execute(
                """
                UPDATE Student
                SET phoneNumber = ?, major = ?, cohortYear = ?, bio = ?
                WHERE studentID = ?
                """,
                (clean_phone, clean_major, clean_cohort, clean_bio, student_id),
            )
            row = conn.execute(
                "SELECT * FROM Student WHERE studentID = ?",
                (student_id,),
            ).fetchone()
            return cls.from_row(row)

    @staticmethod
    def validateAvatar(file_stream, filename, max_bytes=2 * 1024 * 1024):
        if file_stream is None:
            raise StudentDomainError("No avatar file provided.")

        file_stream.seek(0)
        data = file_stream.read(max_bytes + 1)
        file_stream.seek(0)

        if not data:
            raise StudentDomainError("Uploaded file is empty.")
        if len(data) > max_bytes:
            raise StudentDomainError("Avatar file exceeds the 2MB limit.")

        is_jpeg = data.startswith(b"\xff\xd8\xff")
        is_png = data.startswith(b"\x89PNG\r\n\x1a\n")
        if not (is_jpeg or is_png):
            raise StudentDomainError("Only valid JPEG and PNG images are allowed.")

        try:
            with Image.open(io.BytesIO(data)) as img:
                img.verify()
            with Image.open(io.BytesIO(data)) as img:
                fmt = img.format
                width, height = img.size
        except (UnidentifiedImageError, OSError, SyntaxError) as exc:
            raise StudentDomainError("Corrupted or invalid image file.") from exc

        if fmt not in ("JPEG", "PNG"):
            raise StudentDomainError("Only JPEG and PNG images are allowed.")

        ext = "jpg" if fmt == "JPEG" else "png"
        base_name = os.path.basename(filename or "avatar")
        stem = os.path.splitext(base_name)[0]
        safe_stem = _SAFE_STEM_RE.sub("_", stem).strip("_") or "avatar"
        sanitized_filename = f"{safe_stem[:60]}.{ext}"

        return {
            "format": fmt,
            "extension": ext,
            "size_bytes": len(data),
            "width": width,
            "height": height,
            "sanitized_filename": sanitized_filename,
        }

    @classmethod
    def updateProfilePicture(cls, student_id, relative_path):
        if not isinstance(relative_path, str) or not relative_path.strip() or len(relative_path.strip()) > 255:
            raise StudentDomainError("Profile picture path must be a non-empty string of at most 255 characters.")
        clean_path = relative_path.strip()
        with write_transaction() as conn:
            conn.execute(
                "UPDATE Student SET profilePicture = ? WHERE studentID = ?",
                (clean_path, student_id),
            )
            row = conn.execute(
                "SELECT * FROM Student WHERE studentID = ?",
                (student_id,),
            ).fetchone()
            return cls.from_row(row)

    # [PH-19] Student Centralized Dashboard Aggregation (FR-04)
    # What needs to be built here:
    # - getDashboardData(student_id): execute optimized indexed queries returning:
    #   1) active_registrations (joined with Event & Venue, chronological, including ticketCode),
    #   2) bookmarked_events (joined with Event & Venue, chronological),
    #   3) club_memberships (ACTIVE & PENDING rows joined with Club, including officerRoleTitle),
    #   4) unread_announcements & answered_qa_badges (count/items from Announcement & QuestionAnswer tables
    #      for student's active clubs, returning 0/empty gracefully when none exist in Phase 4 seed),
    #   5) discovery_recommendations (upcoming events / open clubs when student has 0 activities per UC-04 Ext 2a).

    @classmethod
    def getDashboardData(cls, student_id):
        conn = get_db_connection()
        try:
            active_registrations = _safe_query(
                conn,
                """
                SELECT r.registrationID, r.ticketCode, r.status, r.attendanceStatus, r.registrationDate,
                       e.eventID, e.title, e.category, e.eventDate, e.startTime, e.endTime,
                       e.posterImage, e.approvalStatus,
                       v.buildingName, v.roomNumber
                FROM EventRegistration r
                JOIN Event e ON r.event_id = e.eventID
                LEFT JOIN Venue v ON e.venue_id = v.venueID
                WHERE r.student_id = ? AND r.status = 'REGISTERED'
                ORDER BY e.eventDate ASC, e.startTime ASC
                """,
                (student_id,),
            )

            bookmarked_events = _safe_query(
                conn,
                """
                SELECT b.bookmarkID, b.createdAt,
                       e.eventID, e.title, e.category, e.eventDate, e.startTime, e.endTime,
                       e.posterImage, e.approvalStatus,
                       v.buildingName, v.roomNumber
                FROM Bookmark b
                JOIN Event e ON b.event_id = e.eventID
                LEFT JOIN Venue v ON e.venue_id = v.venueID
                WHERE b.student_id = ?
                ORDER BY e.eventDate ASC, e.startTime ASC
                """,
                (student_id,),
            )

            club_memberships = _safe_query(
                conn,
                """
                SELECT m.membershipID, m.officerRoleTitle, m.committeeAssigned, m.status, m.joinDate,
                       c.clubID, c.name, c.category, c.logo, c.recruitmentStatus
                FROM Membership m
                JOIN Club c ON m.club_id = c.clubID
                WHERE m.student_id = ? AND m.status IN ('ACTIVE', 'PENDING')
                ORDER BY m.status ASC, c.name ASC
                """,
                (student_id,),
            )

            announcements = _safe_query(
                conn,
                """
                SELECT a.announcementID, a.club_id, a.title, a.content, a.publishDate, a.isPinned,
                       c.name AS clubName
                FROM Announcement a
                JOIN Club c ON a.club_id = c.clubID
                JOIN Membership m ON m.club_id = a.club_id
                WHERE m.student_id = ? AND m.status = 'ACTIVE'
                ORDER BY a.isPinned DESC, a.publishDate DESC
                """,
                (student_id,),
            )

            answered_qa = _safe_query(
                conn,
                """
                SELECT q.qaID, q.club_id, q.questionText, q.answerText, q.askedDate, q.answeredDate,
                       c.name AS clubName
                FROM QuestionAnswer q
                JOIN Club c ON q.club_id = c.clubID
                WHERE q.student_id = ? AND q.isResolved = 1 AND q.isHidden = 0
                ORDER BY q.answeredDate DESC
                """,
                (student_id,),
            )

            discovery_recommendations = {"events": [], "clubs": []}
            if not active_registrations and not bookmarked_events and not club_memberships:
                rec_events = _safe_query(
                    conn,
                    """
                    SELECT e.eventID, e.title, e.category, e.eventDate, e.startTime, e.posterImage,
                           v.buildingName, v.roomNumber
                    FROM Event e
                    LEFT JOIN Venue v ON e.venue_id = v.venueID
                    WHERE e.approvalStatus = 'APPROVED'
                    ORDER BY e.eventDate ASC, e.startTime ASC
                    LIMIT 4
                    """,
                )
                rec_clubs = _safe_query(
                    conn,
                    """
                    SELECT clubID, name, category, logo, recruitmentStatus
                    FROM Club
                    WHERE recruitmentStatus IN ('OPEN', 'BY_APPLICATION')
                    ORDER BY name ASC
                    LIMIT 4
                    """,
                )
                discovery_recommendations = {
                    "events": rec_events,
                    "clubs": rec_clubs,
                }

            return {
                "active_registrations": active_registrations,
                "bookmarked_events": bookmarked_events,
                "club_memberships": club_memberships,
                "unread_announcements": {
                    "count": len(announcements),
                    "items": announcements,
                },
                "answered_qa_badges": {
                    "count": len(answered_qa),
                    "items": answered_qa,
                },
                "discovery_recommendations": discovery_recommendations,
            }
        finally:
            conn.close()
