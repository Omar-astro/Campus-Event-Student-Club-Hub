
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlparse

from src.db import get_db_connection, write_transaction
from src.models.event_proposal import ConflictError

VALID_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")
VALID_STATUSES = ("PENDING", "APPROVED", "REVISION_REQUESTED", "REJECTED")
ADVISOR_EMAIL_DOMAIN = "@zewailcity.edu.eg"
_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+$")


class CharterNotFoundError(LookupError):
    """Charter request does not exist (HTTP 404)."""


class ClubCharterRequest:
    _SELECT = """
        SELECT r.charterID, r.founder_id, r.admin_id, r.proposedClubName,
               r.category, r.mission, r.constitutionDocUrl, r.advisorName,
               r.advisorEmail, r.status, r.feedbackNotes, r.submittedAt,
               s.fullName AS founderName, u.email AS founderEmail,
               s.major AS founderMajor
        FROM ClubCharterRequest r
        JOIN Student s ON s.studentID = r.founder_id
        JOIN User u ON u.userID = s.userID
    """

    @staticmethod
    def _text(value, field, max_len):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required")
        value = value.strip()
        if len(value) > max_len:
            raise ValueError(f"{field} must be at most {max_len} characters")
        return value

    @staticmethod
    def _validate_fields(proposed_name, category, mission, constitution_doc_url,
                         advisor_name, advisor_email):
        name = ClubCharterRequest._text(proposed_name, "Club name", 80)
        mission = ClubCharterRequest._text(mission, "Mission", 2000)
        advisor_name = ClubCharterRequest._text(advisor_name, "Advisor name", 100)

        category = (category or "").strip().upper() if isinstance(category, str) else ""
        if category not in VALID_CATEGORIES:
            raise ValueError(
                "Category must be one of: " + ", ".join(VALID_CATEGORIES)
            )

        url = ClubCharterRequest._text(constitution_doc_url, "Constitution document URL", 500)
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("Constitution document URL must be a valid http(s) link")

        email = ClubCharterRequest._text(advisor_email, "Advisor email", 100).lower()
        local, _, domain = email.partition("@")
        if "@" + domain != ADVISOR_EMAIL_DOMAIN or not _EMAIL_LOCAL_RE.match(local):
            raise ValueError(
                f"Advisor email must be a valid {ADVISOR_EMAIL_DOMAIN} address"
            )
        return name, category, mission, url, advisor_name, email

    @staticmethod
    def _name_taken(conn, proposed_name, exclude_charter_id=None):
        key = proposed_name.strip().lower()
        if conn.execute(
            "SELECT 1 FROM Club WHERE lower(name) = ?", (key,)
        ).fetchone():
            return True
        sql = (
            "SELECT 1 FROM ClubCharterRequest WHERE lower(proposedClubName) = ? "
            "AND status IN ('PENDING', 'REVISION_REQUESTED')"
        )
        params = [key]
        if exclude_charter_id is not None:
            sql += " AND charterID != ?"
            params.append(exclude_charter_id)
        return conn.execute(sql, params).fetchone() is not None

    @staticmethod
    def _row_to_dict(row):
        return dict(row) if row is not None else None

    @staticmethod
    def checkNameAvailable(proposed_name, exclude_charter_id=None):
        """True if no club and no open charter request already uses the name."""
        if not isinstance(proposed_name, str) or not proposed_name.strip():
            raise ValueError("Club name is required")
        conn = get_db_connection()
        try:
            return not ClubCharterRequest._name_taken(
                conn, proposed_name, exclude_charter_id
            )
        finally:
            conn.close()

    @staticmethod
    def getById(charter_id):
        conn = get_db_connection()
        try:
            return ClubCharterRequest._row_to_dict(
                conn.execute(
                    ClubCharterRequest._SELECT + " WHERE r.charterID = ?", (charter_id,)
                ).fetchone()
            )
        finally:
            conn.close()

    @staticmethod
    def getByFounder(founder_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                ClubCharterRequest._SELECT
                + " WHERE r.founder_id = ? ORDER BY r.submittedAt DESC, r.charterID DESC",
                (founder_id,),
            ).fetchall()
            return [ClubCharterRequest._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def listAll(status=None):
        """Admin review queue, oldest first. Optional status filter."""
        params = []
        sql = ClubCharterRequest._SELECT
        if status:
            status = status.upper()
            if status not in VALID_STATUSES:
                raise ValueError("Invalid charter status")
            sql += " WHERE r.status = ?"
            params.append(status)
        sql += " ORDER BY r.submittedAt, r.charterID"
        conn = get_db_connection()
        try:
            return [
                ClubCharterRequest._row_to_dict(r)
                for r in conn.execute(sql, params).fetchall()
            ]
        finally:
            conn.close()

    @staticmethod
    def submit(founder_id, proposed_name, category, mission, constitution_doc_url,
               advisor_name, advisor_email):
        name, category, mission, url, advisor_name, advisor_email = (
            ClubCharterRequest._validate_fields(
                proposed_name, category, mission, constitution_doc_url,
                advisor_name, advisor_email,
            )
        )

        with write_transaction() as conn:
            founder = conn.execute(
                "SELECT studentID FROM Student WHERE studentID = ?", (founder_id,)
            ).fetchone()
            if founder is None:
                raise ValueError("Student not found")

            if ClubCharterRequest._name_taken(conn, name):
                raise ConflictError("A club or pending charter request already uses this name")

            try:
                cursor = conn.execute(
                    """
                    INSERT INTO ClubCharterRequest
                        (founder_id, proposedClubName, category, mission, constitutionDocUrl,
                         advisorName, advisorEmail, status, submittedAt)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
                    """,
                    (founder_id, name, category, mission, url, advisor_name,
                     advisor_email, datetime.now(timezone.utc).isoformat()),
                )
            except sqlite3.IntegrityError:
                raise ConflictError("This club name was already used by a previous application")
            charter_id = cursor.lastrowid

        return ClubCharterRequest.getById(charter_id)

    @staticmethod
    def resubmit(charter_id, founder_id, proposed_name, category, mission,
                 constitution_doc_url, advisor_name, advisor_email):
        """
        Founder edits and resubmits a charter in REVISION_REQUESTED; status
        returns to PENDING and the packet re-enters the review queue.
        """
        name, category, mission, url, advisor_name, advisor_email = (
            ClubCharterRequest._validate_fields(
                proposed_name, category, mission, constitution_doc_url,
                advisor_name, advisor_email,
            )
        )

        with write_transaction() as conn:
            row = conn.execute(
                "SELECT founder_id, status FROM ClubCharterRequest WHERE charterID = ?",
                (charter_id,),
            ).fetchone()
            if row is None or row["founder_id"] != founder_id:
                raise CharterNotFoundError("Charter application not found")
            if row["status"] != "REVISION_REQUESTED":
                raise ConflictError("Only charters with a requested revision can be resubmitted")

            if ClubCharterRequest._name_taken(conn, name, exclude_charter_id=charter_id):
                raise ConflictError("A club or pending charter request already uses this name")

            try:
                conn.execute(
                    """
                    UPDATE ClubCharterRequest
                    SET proposedClubName = ?, category = ?, mission = ?, constitutionDocUrl = ?,
                        advisorName = ?, advisorEmail = ?, status = 'PENDING', submittedAt = ?
                    WHERE charterID = ?
                    """,
                    (name, category, mission, url, advisor_name, advisor_email,
                     datetime.now(timezone.utc).isoformat(), charter_id),
                )
            except sqlite3.IntegrityError:
                raise ConflictError("This club name was already used by a previous application")

        return ClubCharterRequest.getById(charter_id)