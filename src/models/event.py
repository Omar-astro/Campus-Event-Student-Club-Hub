from datetime import datetime
import sqlite3

from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog
from src.models.venue import Venue


class EventNotFoundError(LookupError):
    """Raised when a requested or approved event cannot be found."""


class EventDomainError(ValueError):
    """Raised when event inputs violate business or scheduling rules."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class EventConflictError(EventDomainError):
    """Raised on venue time-slot collisions or invalid state transitions (HTTP 409)."""

    def __init__(self, message):
        super().__init__(message, status_code=409)

class Event:
    def __init__(
        self, eventID, club_id, venue_id, title, description,
        category, majorFocus, eventDate, startTime, endTime,
        capacity, posterImage, approvalStatus
    ):
        self.eventID = eventID
        self.club_id = club_id
        self.venue_id = venue_id
        self.title = title
        self.description = description
        self.category = category
        self.majorFocus = majorFocus
        self.eventDate = eventDate
        self.startTime = startTime
        self.endTime = endTime
        self.capacity = capacity
        self.posterImage = posterImage
        self.approvalStatus = approvalStatus

    @staticmethod
    def _base_query():
        return """
            SELECT
                e.*,
                v.buildingName,
                v.roomNumber,
                v.seatingCapacity,
                COALESCE(c.name, 'University Administration') AS hostName,
                (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                      AND r.status = 'REGISTERED'
                ) AS registeredCount,
                e.capacity - (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                      AND r.status = 'REGISTERED'
                ) AS availableSeats
            FROM Event e
            JOIN Venue v ON v.venueID = e.venue_id
            LEFT JOIN Club c ON c.clubID = e.club_id
        """

    @staticmethod
    def _row_to_dict(row):
        if row is None:
            return None
        data = dict(row)
        if "availableSeats" in data and data["availableSeats"] is not None:
            data["capacityStatus"] = "Open" if data["availableSeats"] > 0 else "Full"
        return data

    @staticmethod
    def _validate_capacity(event):
        if event and event["capacity"] > event["seatingCapacity"]:
            raise ValueError("Event capacity cannot exceed venue seating capacity")

    @staticmethod
    def _normalize_bool(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes")
        return bool(value)

    @classmethod
    def listEvents(
        cls,
        search=None,
        category=None,
        major=None,
        date_from=None,
        date_to=None,
        only_open=False
    ):
        """Return approved events matching optional search, tag, date, and openness filters."""
        sql = cls._base_query() + " WHERE e.approvalStatus = 'APPROVED'"
        params = []

        if search and search.strip():
            term = f"%{search.strip()}%"
            sql += """
                AND (
                    e.title LIKE ?
                    OR COALESCE(e.description, '') LIKE ?
                    OR COALESCE(c.name, 'University Administration') LIKE ?
                    OR v.buildingName LIKE ?
                    OR v.roomNumber LIKE ?
                )
            """
            params.extend([term, term, term, term, term])

        if category and category.strip():
            sql += " AND LOWER(e.category) = LOWER(?)"
            params.append(category.strip())

        if major and major.strip():
            sql += """
                AND (
                    LOWER(e.majorFocus) = LOWER(?)
                    OR e.majorFocus IN ('All', 'All Majors')
                    OR e.majorFocus IS NULL
                )
            """
            params.append(major.strip())

        if date_from:
            sql += " AND e.eventDate >= ?"
            params.append(date_from)

        if date_to:
            sql += " AND e.eventDate <= ?"
            params.append(date_to)

        if cls._normalize_bool(only_open):
            sql += """
                AND e.capacity - (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                      AND r.status = 'REGISTERED'
                ) > 0
            """

        sql += " ORDER BY e.eventDate, e.startTime, e.eventID"

        conn = get_db_connection()
        try:
            fetched = conn.execute(sql, tuple(params)).fetchall()
        finally:
            conn.close()

        events = [cls._row_to_dict(r) for r in fetched]
        for event in events:
            cls._validate_capacity(event)
        return events

    @classmethod
    def getById(cls, event_id):
        """Fetch a single event with venue, host, and derived capacity details."""
        conn = get_db_connection()
        try:
            fetched = conn.execute(
                cls._base_query() + """
                    WHERE e.eventID = ?
                      AND e.approvalStatus IN ('APPROVED', 'CANCELLED')
                """,
                (event_id,)
            ).fetchone()
        finally:
            conn.close()

        event = cls._row_to_dict(fetched)
        cls._validate_capacity(event)
        return event

    @staticmethod
    def getAvailableCapacity(event_id, conn=None):
        """Compute remaining seats for an approved event."""
        owns_connection = conn is None
        if owns_connection:
            conn = get_db_connection()
        try:
            data = conn.execute(
                """
                SELECT
                    e.capacity,
                    e.approvalStatus,
                    v.seatingCapacity,
                    COUNT(CASE WHEN r.status = 'REGISTERED' THEN 1 END) AS registeredCount
                FROM Event e
                JOIN Venue v ON v.venueID = e.venue_id
                LEFT JOIN EventRegistration r ON r.event_id = e.eventID
                WHERE e.eventID = ?
                GROUP BY e.eventID, e.capacity, e.approvalStatus, v.seatingCapacity
                """,
                (event_id,)
            ).fetchone()

            if not data or data["approvalStatus"] != "APPROVED":
                raise EventNotFoundError("Event not found")

            if data["capacity"] > data["seatingCapacity"]:
                raise ValueError("Event capacity cannot exceed venue seating capacity")

            return int(data["capacity"] - data["registeredCount"])
        finally:
            if owns_connection:
                conn.close()

    @classmethod
    def isFull(cls, event_id, conn=None):
        return cls.getAvailableCapacity(event_id, conn) <= 0

    @classmethod
    def getEventsDueForReminder(cls, window_start, window_end):
        """Return approved events whose start datetime falls within [window_start, window_end]."""
        start_str = (
            window_start.strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(window_start, datetime)
            else str(window_start)
        )
        end_str = (
            window_end.strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(window_end, datetime)
            else str(window_end)
        )

        conn = get_db_connection()
        try:
            fetched = conn.execute(
                """
                SELECT
                    e.*,
                    v.buildingName,
                    v.roomNumber,
                    v.seatingCapacity,
                    COALESCE(c.name, 'University Administration') AS hostName
                FROM Event e
                JOIN Venue v ON v.venueID = e.venue_id
                LEFT JOIN Club c ON c.clubID = e.club_id
                WHERE e.approvalStatus = 'APPROVED'
                  AND datetime(e.eventDate || ' ' || e.startTime)
                      BETWEEN datetime(?) AND datetime(?)
                ORDER BY e.eventDate, e.startTime
                """,
                (start_str, end_str)
            ).fetchall()
        finally:
            conn.close()

        return [cls._row_to_dict(r) for r in fetched]

    @staticmethod
    def isClubOfficer(student_id, club_id):
        """Check whether a student holds an active officer role for the given club."""
        if not student_id or club_id is None:
            return False
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT 1
                FROM Membership
                WHERE student_id = ?
                  AND club_id = ?
                  AND status = 'ACTIVE'
                  AND officerRoleTitle IS NOT NULL
                  AND TRIM(officerRoleTitle) <> ''
                LIMIT 1
                """,
                (student_id, club_id)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def hasReminderBeenDispatched(event_id):
        """Check AuditLog to prevent duplicate registration reminders in the 24h window."""
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT 1
                FROM AuditLog
                WHERE actionType = 'EVENT_REMINDER_SENT'
                  AND targetEntity = ?
                LIMIT 1
                """,
                (f"Event:{event_id}",)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def recordReminderDispatched(event_id, recipient_count):
        """Record that 24-hour reminders were dispatched for this event."""
        with write_transaction() as conn:
            conn.execute(
                """
                INSERT INTO AuditLog (user_id, actionType, targetEntity, details, timestamp)
                VALUES (NULL, 'EVENT_REMINDER_SENT', ?, ?, datetime('now'))
                """,
                (f"Event:{event_id}", f"Dispatched reminders to {recipient_count} recipients")
            )

    @staticmethod
    def hasRecipientReminderBeenDispatched(event_id, email):
        import hashlib
        recipient_key = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()[:16]
        target = f"Event:{event_id}:{recipient_key}"
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT 1 FROM AuditLog WHERE actionType = 'EVENT_REMINDER_SENT' AND targetEntity = ? LIMIT 1",
                (target,)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def recordRecipientReminderDispatched(event_id, email):
        import hashlib
        recipient_key = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()[:16]
        target = f"Event:{event_id}:{recipient_key}"
        with write_transaction() as conn:
            conn.execute(
                """
                INSERT INTO AuditLog (user_id, actionType, targetEntity, details, timestamp)
                VALUES (NULL, 'EVENT_REMINDER_SENT', ?, ?, datetime('now'))
                """,
                (target, f"Reminder sent to {email}")
            )

# =========================================================================
# [P5-30] Phase 5 Event Model Extensions (FR-17 & FR-20)
# Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
# =========================================================================

    @staticmethod
    def _ensure_venue_available(conn, venue_id, event_date, start_time, end_time, exclude_proposal_id=None):
        """Check Venue.isAvailable (P5-18) if available, otherwise run the SQL overlap query."""
        if hasattr(Venue, "isAvailable"):
            is_avail, _ = Venue.isAvailable(
                venue_id,
                event_date,
                start_time,
                end_time,
                exclude_proposal_id=exclude_proposal_id,
                conn=conn,
            )
            if not is_avail:
                raise EventConflictError("Venue is already booked for that date and time window.")
            return

        conflict = conn.execute(
            """
            SELECT 1 FROM Event
            WHERE venue_id = ? AND eventDate = ? AND approvalStatus = 'APPROVED'
              AND startTime < ? AND endTime > ?
            UNION ALL
            SELECT 1 FROM EventProposal
            WHERE venue_id = ? AND requestedDate = ? AND status = 'PENDING'
              AND (? IS NULL OR proposalID <> ?)
              AND startTime < ? AND endTime > ?
            LIMIT 1
            """,
            (
                venue_id, event_date, end_time, start_time,
                venue_id, event_date, exclude_proposal_id, exclude_proposal_id, end_time, start_time,
            ),
        ).fetchone()
        if conflict is not None:
            raise EventConflictError("Venue is already booked for that date and time window.")

    @staticmethod
    def createFromProposal(conn, proposal):
        """Insert an APPROVED Event inside an active transaction from an approved EventProposal."""
        if isinstance(proposal, sqlite3.Row):
            data = dict(proposal)
        elif isinstance(proposal, dict):
            data = proposal
        else:
            data = vars(proposal)

        cursor = conn.execute(
            """
            INSERT INTO Event (
                club_id, venue_id, title, description, category, majorFocus,
                eventDate, startTime, endTime, capacity, posterImage, approvalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
            """,
            (
                data["club_id"],
                data["venue_id"],
                data["title"],
                data.get("description"),
                data.get("category"),
                data.get("majorFocus"),
                data["requestedDate"],
                data["startTime"],
                data["endTime"],
                data["expectedAttendance"],
                data.get("posterImage"),
            ),
        )
        return cursor.lastrowid

    @classmethod
    def createOfficial(
        cls,
        venue_id,
        title,
        description,
        category,
        major_focus,
        event_date,
        start_time,
        end_time,
        capacity,
        admin_user_id,
        ip_address=None,
    ):
        """Publish an official campus-wide Event (club_id=NULL) with venue & audit checks."""
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
            raise EventDomainError("Event title is required and must be at most 120 characters.")
        if not event_date or not start_time or not end_time or str(start_time) >= str(end_time):
            raise EventDomainError("Valid event date and time window (startTime < endTime) are required.")

        Venue.checkCapacity(venue_id, capacity)

        clean_title = title.strip()
        with write_transaction() as conn:
            cls._ensure_venue_available(conn, venue_id, event_date, start_time, end_time)
            cursor = conn.execute(
                """
                INSERT INTO Event (
                    club_id, venue_id, title, description, category, majorFocus,
                    eventDate, startTime, endTime, capacity, posterImage, approvalStatus
                ) VALUES (NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 'APPROVED')
                """,
                (
                    venue_id,
                    clean_title,
                    description,
                    category,
                    major_focus,
                    event_date,
                    start_time,
                    end_time,
                    capacity,
                ),
            )
            event_id = cursor.lastrowid
            AuditLog.record(
                user_id=admin_user_id,
                action_type="OFFICIAL_EVENT_PUBLISHED",
                target_entity=f"Event:{event_id}",
                details=f"Published official event '{clean_title}' on {event_date}",
                ip_address=ip_address,
                conn=conn,
            )
            row = conn.execute(cls._base_query() + " WHERE e.eventID = ?", (event_id,)).fetchone()
            return cls._row_to_dict(row)

    @classmethod
    def cancel(cls, event_id, admin_user_id, reason=None, ip_address=None):
        """Cancel an approved event, log AuditLog, and return (event_dict, recipient_emails)."""
        with write_transaction() as conn:
            existing = conn.execute(
                "SELECT eventID, title, approvalStatus FROM Event WHERE eventID = ?",
                (event_id,),
            ).fetchone()
            if existing is None:
                raise EventNotFoundError("Event not found")
            if existing["approvalStatus"] == "CANCELLED":
                raise EventConflictError("Event is already cancelled.")

            conn.execute(
                "UPDATE Event SET approvalStatus = 'CANCELLED' WHERE eventID = ?",
                (event_id,),
            )

            email_rows = conn.execute(
                """
                SELECT u.email
                FROM EventRegistration r
                JOIN Student s ON s.studentID = r.student_id
                JOIN User u ON u.userID = s.userID
                WHERE r.event_id = ? AND r.status = 'REGISTERED'
                UNION
                SELECT u.email
                FROM Bookmark b
                JOIN Student s ON s.studentID = b.student_id
                JOIN User u ON u.userID = s.userID
                WHERE b.event_id = ?
                ORDER BY email ASC
                """,
                (event_id, event_id),
            ).fetchall()
            recipient_emails = [row["email"] for row in email_rows]

            clean_reason = reason.strip() if isinstance(reason, str) and reason.strip() else "Administrative cancellation"
            AuditLog.record(
                user_id=admin_user_id,
                action_type="EVENT_CANCELLED",
                target_entity=f"Event:{event_id}",
                details=f"Cancelled '{existing['title']}': {clean_reason}",
                ip_address=ip_address,
                conn=conn,
            )

            row = conn.execute(cls._base_query() + " WHERE e.eventID = ?", (event_id,)).fetchone()
            return cls._row_to_dict(row), recipient_emails
