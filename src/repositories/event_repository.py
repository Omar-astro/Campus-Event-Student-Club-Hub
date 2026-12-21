"""[B1C-03] BONUS 1C (+1.0 Grade): Event, Venue & Proposal Repositories, Owner: Abdelrahman Rabee"""

from datetime import datetime, timezone
import sqlite3

from src.repositories.base_repository import BaseRepository

_EVENT_SELECT = """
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

_PROPOSAL_SELECT = """
        SELECT p.proposalID, p.club_id, c.name AS clubName,
               p.venue_id, v.buildingName, v.roomNumber, v.seatingCapacity,
               p.admin_id, p.event_id, p.title, p.description, p.category,
               p.requestedDate, p.startTime, p.endTime, p.expectedAttendance,
               p.status, p.adminFeedback, p.submittedAt
        FROM EventProposal p
        JOIN Venue v ON v.venueID = p.venue_id
        JOIN Club c ON c.clubID = p.club_id
    """

_VENUE_COLUMNS = "venueID, buildingName, roomNumber, seatingCapacity"

_EMAIL_JOIN = """
    JOIN Student s ON s.studentID = {0}.student_id
    JOIN User u ON u.userID = s.userID
"""


def _now():
    return datetime.now(timezone.utc).isoformat()


class VenueRepository(BaseRepository):
    table_name = "Venue"

    def get_by_id(self, venue_id, conn=None):
        return self.fetch_one(
            f"SELECT {_VENUE_COLUMNS} FROM Venue WHERE venueID = ?", (venue_id,), conn=conn)

    def list_all(self):
        return self.fetch_all(
            f"SELECT {_VENUE_COLUMNS} FROM Venue ORDER BY buildingName, roomNumber")

    def find_overlapping_bookings(self, venue_id, date, start_time, end_time,
                                  exclude_proposal_id=None, conn=None):
        """APPROVED events, then PENDING proposals, overlapping [start_time, end_time)."""
        events = self.fetch_all(
            """
            SELECT 'EVENT' AS type, eventID AS id, title, startTime, endTime
            FROM Event
            WHERE venue_id = ? AND eventDate = ? AND approvalStatus = 'APPROVED'
              AND startTime < ? AND endTime > ?
            ORDER BY startTime
            """,
            (venue_id, date, end_time, start_time), conn=conn)
        proposals = self.fetch_all(
            """
            SELECT 'PROPOSAL' AS type, proposalID AS id, title, startTime, endTime
            FROM EventProposal
            WHERE venue_id = ? AND requestedDate = ? AND status = 'PENDING'
              AND startTime < ? AND endTime > ?
              AND (? IS NULL OR proposalID != ?)
            ORDER BY startTime
            """,
            (venue_id, date, end_time, start_time, exclude_proposal_id, exclude_proposal_id),
            conn=conn)
        return events + proposals

    def list_bookings_on(self, venue_id, date, conn=None, exclude_proposal_id=None):
        return self.fetch_all(
            """
            SELECT startTime, endTime FROM Event
            WHERE venue_id = ? AND eventDate = ? AND approvalStatus = 'APPROVED'
            UNION ALL
            SELECT startTime, endTime FROM EventProposal
            WHERE venue_id = ? AND requestedDate = ? AND status = 'PENDING'
              AND (? IS NULL OR proposalID != ?)
            """,
            (venue_id, date, venue_id, date, exclude_proposal_id, exclude_proposal_id), conn=conn)


class EventRepository(BaseRepository):
    table_name = "Event"

    def list_filtered(self, search=None, category=None, major=None,
                      date_from=None, date_to=None, only_open=False):
        sql = _EVENT_SELECT + " WHERE e.approvalStatus = 'APPROVED'"
        params = []
        if search:
            sql += """
                AND (e.title LIKE ? OR COALESCE(e.description, '') LIKE ?
                     OR COALESCE(c.name, 'University Administration') LIKE ?
                     OR v.buildingName LIKE ? OR v.roomNumber LIKE ?)
            """
            params += [f"%{search}%"] * 5
        if category:
            sql += " AND LOWER(e.category) = LOWER(?)"
            params.append(category)
        if major:
            sql += """
                AND (LOWER(e.majorFocus) = LOWER(?)
                     OR e.majorFocus IN ('All', 'All Majors') OR e.majorFocus IS NULL)
            """
            params.append(major)
        if date_from:
            sql += " AND e.eventDate >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND e.eventDate <= ?"
            params.append(date_to)
        if only_open:
            sql += """
                AND e.capacity - (SELECT COUNT(*) FROM EventRegistration r
                                  WHERE r.event_id = e.eventID AND r.status = 'REGISTERED') > 0
            """
        sql += " ORDER BY e.eventDate, e.startTime, e.eventID"
        return self.fetch_all(sql, params)

    def get_detail_with_capacity(self, event_id, conn=None, public_only=False):
        sql = _EVENT_SELECT + " WHERE e.eventID = ?"
        if public_only:
            sql += " AND e.approvalStatus IN ('APPROVED', 'CANCELLED')"
        return self.fetch_one(sql, (event_id,), conn=conn)

    def count_active_registrations(self, event_id, conn=None):
        """Capacity row with registeredCount, or None if the event does not exist."""
        return self.fetch_one(
            """
            SELECT e.capacity, e.approvalStatus, v.seatingCapacity,
                   COUNT(CASE WHEN r.status = 'REGISTERED' THEN 1 END) AS registeredCount
            FROM Event e
            JOIN Venue v ON v.venueID = e.venue_id
            LEFT JOIN EventRegistration r ON r.event_id = e.eventID
            WHERE e.eventID = ?
            GROUP BY e.eventID, e.capacity, e.approvalStatus, v.seatingCapacity
            """,
            (event_id,), conn=conn)

    def _insert(self, conn, values):
        return conn.execute(
            """
            INSERT INTO Event (
                club_id, venue_id, title, description, category, majorFocus,
                eventDate, startTime, endTime, capacity, posterImage, approvalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED')
            """,
            values).lastrowid

    def create_from_proposal(self, data, conn):
        return self._insert(conn, (
            data["club_id"], data["venue_id"], data["title"], data.get("description"),
            data.get("category"), data.get("majorFocus"), data["requestedDate"],
            data["startTime"], data["endTime"], data["expectedAttendance"],
            data.get("posterImage")))

    def create_official(self, conn, venue_id, title, description, category, major_focus,
                        event_date, start_time, end_time, capacity):
        return self._insert(conn, (
            None, venue_id, title, description, category, major_focus,
            event_date, start_time, end_time, capacity, None))

    def get_status(self, event_id, conn=None):
        return self.fetch_one(
            "SELECT eventID, title, capacity, approvalStatus FROM Event WHERE eventID = ?",
            (event_id,), conn=conn)

    def mark_cancelled(self, event_id, conn=None):
        return self.execute(
            "UPDATE Event SET approvalStatus = 'CANCELLED' WHERE eventID = ?",
            (event_id,), conn=conn)

    def list_cancellation_recipients(self, event_id, conn=None):
        rows = self.fetch_all(
            "SELECT u.email FROM EventRegistration r" + _EMAIL_JOIN.format("r")
            + "WHERE r.event_id = ? AND r.status = 'REGISTERED' "
            + "UNION SELECT u.email FROM Bookmark b" + _EMAIL_JOIN.format("b")
            + "WHERE b.event_id = ? ORDER BY email ASC",
            (event_id, event_id), conn=conn)
        return [row["email"] for row in rows]

    def list_due_for_reminder(self, start, end):
        return self.fetch_all(
            """
            SELECT e.*, v.buildingName, v.roomNumber, v.seatingCapacity,
                   COALESCE(c.name, 'University Administration') AS hostName
            FROM Event e
            JOIN Venue v ON v.venueID = e.venue_id
            LEFT JOIN Club c ON c.clubID = e.club_id
            WHERE e.approvalStatus = 'APPROVED'
              AND datetime(e.eventDate || ' ' || e.startTime) BETWEEN datetime(?) AND datetime(?)
            ORDER BY e.eventDate, e.startTime
            """,
            (start, end))

    def is_active_officer(self, student_id, club_id):
        return self.fetch_one(
            """
            SELECT 1 FROM Membership
            WHERE student_id = ? AND club_id = ? AND status = 'ACTIVE'
              AND officerRoleTitle IS NOT NULL AND TRIM(officerRoleTitle) <> ''
            LIMIT 1
            """,
            (student_id, club_id)) is not None

    def has_reminder_log(self, target):
        return self.fetch_one(
            "SELECT 1 FROM AuditLog WHERE actionType = 'EVENT_REMINDER_SENT' "
            "AND targetEntity = ? LIMIT 1", (target,)) is not None

    def insert_reminder_log(self, target, details):
        self.execute(
            "INSERT INTO AuditLog (user_id, actionType, targetEntity, details, timestamp) "
            "VALUES (NULL, 'EVENT_REMINDER_SENT', ?, ?, datetime('now'))", (target, details))


class EventRegistrationRepository(BaseRepository):
    table_name = "EventRegistration"

    def get_student_registration(self, student_id, event_id, conn=None):
        return self.fetch_one(
            "SELECT * FROM EventRegistration WHERE student_id = ? AND event_id = ? "
            "AND status = 'REGISTERED'", (student_id, event_id), conn=conn)

    def get_by_id(self, registration_id, conn=None):
        return self.fetch_one(
            "SELECT * FROM EventRegistration WHERE registrationID = ?",
            (registration_id,), conn=conn)

    def _count(self, conn, event_id):
        return self.fetch_one(
            "SELECT COUNT(*) AS total FROM EventRegistration "
            "WHERE event_id = ? AND status = 'REGISTERED'", (event_id,), conn=conn)["total"]

    def create_atomic_registration(self, student_id, event_id, ticket_factory):
        """Return (outcome, registration); outcome is ok, not_found, duplicate or full."""
        with self.transaction() as conn:
            event = conn.execute(
                "SELECT capacity, approvalStatus FROM Event WHERE eventID = ?",
                (event_id,)).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                return "not_found", None
            if self.get_student_registration(student_id, event_id, conn=conn):
                return "duplicate", None
            available = event["capacity"] - self._count(conn, event_id)
            if available <= 0:
                return "full", None
            for attempt in range(5):
                try:
                    cursor = conn.execute(
                        """
                        INSERT INTO EventRegistration (
                            student_id, event_id, registrationDate, status,
                            attendanceStatus, ticketCode, checkedInAt
                        ) VALUES (?, ?, ?, 'REGISTERED', 'ABSENT', ?, NULL)
                        """,
                        (student_id, event_id, _now(), ticket_factory()))
                    break
                except sqlite3.IntegrityError as error:
                    if "ticketCode" in str(error) and attempt < 4:
                        continue
                    if "EventRegistration.student_id" in str(error):
                        return "duplicate", None
                    raise
            result = self.get_by_id(cursor.lastrowid, conn=conn)
            result["remainingSeats"] = available - 1
            return "ok", result

    def insert_promoted(self, student_id, event_id, ticket_factory, conn):
        """Issue a ticket inside the caller's transaction, retrying code collisions."""
        for attempt in range(5):
            code = ticket_factory()
            try:
                conn.execute(
                    "INSERT INTO EventRegistration (student_id, event_id, registrationDate, "
                    "status, attendanceStatus, ticketCode) VALUES (?, ?, ?, 'REGISTERED', 'ABSENT', ?)",
                    (student_id, event_id, _now(), code))
                return code
            except sqlite3.IntegrityError as error:
                if "ticketCode" not in str(error) or attempt == 4:
                    raise

    def cancel(self, student_id, event_id, on_seat_freed=None):
        """Return (outcome, data); outcome is ok, not_found or not_registered."""
        with self.transaction() as conn:
            event = conn.execute(
                "SELECT capacity, approvalStatus FROM Event WHERE eventID = ?",
                (event_id,)).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                return "not_found", None
            current = self.get_student_registration(student_id, event_id, conn=conn)
            if current is None:
                return "not_registered", None
            conn.execute(
                "UPDATE EventRegistration SET status = 'CANCELLED' WHERE registrationID = ?",
                (current["registrationID"],))
            promoted = on_seat_freed(conn) if on_seat_freed else None
            return "ok", {
                "promoted": promoted,
                "registrationID": current["registrationID"],
                "status": "CANCELLED",
                "remainingSeats": event["capacity"] - self._count(conn, event_id),
            }

    def list_roster(self, event_id):
        return self.fetch_all(
            """
            SELECT S.studentID, S.fullName, S.major, ER.registrationID,
                   ER.ticketCode, ER.attendanceStatus, ER.checkedInAt
            FROM EventRegistration ER
            JOIN Student S ON ER.student_id = S.studentID
            WHERE ER.event_id = ? AND ER.status = 'REGISTERED'
            ORDER BY S.fullName ASC
            """,
            (event_id,))

    def update_attendance(self, event_id, registration_id, status, checked_in_at):
        """Return the updated registration, or None if there is no active one."""
        with self.transaction() as conn:
            cursor = conn.execute(
                "UPDATE EventRegistration SET attendanceStatus = ?, checkedInAt = ? "
                "WHERE registrationID = ? AND event_id = ? AND status = 'REGISTERED'",
                (status, checked_in_at, registration_id, event_id))
            if cursor.rowcount == 0:
                return None
            return self.get_by_id(registration_id, conn=conn)

    def list_registered_emails(self, event_id):
        rows = self.fetch_all(
            "SELECT DISTINCT u.email FROM EventRegistration r" + _EMAIL_JOIN.format("r")
            + "WHERE r.event_id = ? AND r.status = 'REGISTERED' ORDER BY u.email", (event_id,))
        return [row["email"] for row in rows]


class EventWaitlistRepository(BaseRepository):
    """FR-21 queue. Methods take the caller's transaction connection where atomicity matters."""

    table_name = "EventWaitlist"

    def find_waiting(self, student_id, event_id, conn=None):
        return self.fetch_one(
            "SELECT * FROM EventWaitlist WHERE student_id = ? AND event_id = ? "
            "AND status = 'WAITING'", (student_id, event_id), conn=conn)

    def insert(self, student_id, event_id, conn):
        conn.execute(
            "INSERT INTO EventWaitlist (student_id, event_id, joinedAt, status) "
            "VALUES (?, ?, ?, 'WAITING')", (student_id, event_id, _now()))

    def set_status(self, waitlist_id, status, conn):
        conn.execute(
            "UPDATE EventWaitlist SET status = ?, promotedAt = ? WHERE waitlistID = ?",
            (status, _now() if status == "PROMOTED" else None, waitlist_id))

    def list_waiting(self, event_id, conn=None):
        """WAITING entries in FIFO order."""
        return self.fetch_all(
            "SELECT w.waitlistID, w.student_id, w.joinedAt, s.fullName, u.email "
            "FROM EventWaitlist w" + _EMAIL_JOIN.format("w")
            + "WHERE w.event_id = ? AND w.status = 'WAITING' "
            "ORDER BY w.joinedAt, w.waitlistID", (event_id,), conn=conn)


class BookmarkRepository(BaseRepository):
    table_name = "Bookmark"

    def toggle(self, student_id, event_id):
        """True/False for the new state, or None if the event is not approved."""
        with self.transaction() as conn:
            event = conn.execute(
                "SELECT approvalStatus FROM Event WHERE eventID = ?", (event_id,)).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                return None
            removed = conn.execute(
                "DELETE FROM Bookmark WHERE student_id = ? AND event_id = ?",
                (student_id, event_id)).rowcount
            if removed:
                return False
            conn.execute(
                "INSERT INTO Bookmark (student_id, event_id, reminderSent, createdAt) "
                "VALUES (?, ?, 0, ?)", (student_id, event_id, _now()))
            return True

    def exists(self, student_id, event_id):
        return self.fetch_one(
            "SELECT 1 FROM Bookmark WHERE student_id = ? AND event_id = ? LIMIT 1",
            (student_id, event_id)) is not None

    def list_by_student(self, student_id):
        return self.fetch_all(
            """
            SELECT e.*, v.buildingName, v.roomNumber,
                   COALESCE(c.name, 'University Administration') AS hostName,
                   b.reminderSent, b.createdAt AS bookmarkedAt
            FROM Bookmark b
            JOIN Event e ON e.eventID = b.event_id
            JOIN Venue v ON v.venueID = e.venue_id
            LEFT JOIN Club c ON c.clubID = e.club_id
            WHERE b.student_id = ?
            ORDER BY e.eventDate, e.startTime
            """,
            (student_id,))

    def list_pending_reminder_targets(self, event_id):
        rows = self.fetch_all(
            "SELECT DISTINCT u.email FROM Bookmark b" + _EMAIL_JOIN.format("b")
            + "WHERE b.event_id = ? AND b.reminderSent = 0 ORDER BY u.email", (event_id,))
        return [row["email"] for row in rows]

    def mark_reminder_sent(self, event_id, email=None):
        """Mark one recipient, or everyone when email is None. Returns the row count."""
        sql = "UPDATE Bookmark SET reminderSent = 1 WHERE event_id = ? AND reminderSent = 0"
        params = [event_id]
        if email is not None:
            sql += (" AND student_id IN (SELECT s.studentID FROM Student s "
                    "JOIN User u ON u.userID = s.userID WHERE LOWER(u.email) = LOWER(?))")
            params.append(email)
        with self.transaction() as conn:
            return conn.execute(sql, params).rowcount


class EventProposalRepository(BaseRepository):
    """Write methods take callbacks so business rules run inside the same transaction."""

    table_name = "EventProposal"

    def get_by_id(self, proposal_id, conn=None):
        return self.fetch_one(
            _PROPOSAL_SELECT + " WHERE p.proposalID = ?", (proposal_id,), conn=conn)

    def list_by_club(self, club_id):
        return self.fetch_all(
            _PROPOSAL_SELECT + " WHERE p.club_id = ? ORDER BY p.submittedAt DESC, p.proposalID DESC",
            (club_id,))

    def list_by_status(self, status):
        return self.fetch_all(
            _PROPOSAL_SELECT + " WHERE p.status = ? ORDER BY p.submittedAt, p.proposalID", (status,))

    def club_exists(self, club_id, conn=None):
        return self.fetch_one(
            "SELECT 1 FROM Club WHERE clubID = ?", (club_id,), conn=conn) is not None

    def insert_with_hold(self, values, check):
        """values: the nine columns below, in order. check(conn) raises to abort."""
        with self.transaction() as conn:
            check(conn)
            return conn.execute(
                """
                INSERT INTO EventProposal
                    (club_id, venue_id, title, description, category, requestedDate,
                     startTime, endTime, expectedAttendance, status, submittedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
                """,
                (*values, _now())).lastrowid

    def resubmit(self, proposal_id, values, conn):
        """values: the eight editable columns, in order. Re-queues and clears the old decision."""
        conn.execute(
            """
            UPDATE EventProposal
            SET venue_id = ?, title = ?, description = ?, category = ?, requestedDate = ?,
                startTime = ?, endTime = ?, expectedAttendance = ?, status = 'PENDING',
                admin_id = NULL, adminFeedback = NULL, submittedAt = ?
            WHERE proposalID = ?
            """,
            (*values, _now(), proposal_id))

    def add_revision(self, proposal_id, previous_status, snapshot, feedback, conn):
        conn.execute(
            """
            INSERT INTO EventProposalRevision
                (proposal_id, revisionNo, previousStatus, previousSnapshot,
                 adminFeedbackAtTime, revisedAt)
            SELECT ?, COALESCE(MAX(revisionNo), 0) + 1, ?, ?, ?, ?
            FROM EventProposalRevision WHERE proposal_id = ?
            """,
            (proposal_id, previous_status, snapshot, feedback, _now(), proposal_id))

    def list_revisions(self, proposal_id):
        return self.fetch_all(
            "SELECT revisionNo, previousStatus, previousSnapshot, adminFeedbackAtTime, revisedAt "
            "FROM EventProposalRevision WHERE proposal_id = ? ORDER BY revisionNo", (proposal_id,))

    def count_revisions_by_club(self, club_id):
        rows = self.fetch_all(
            "SELECT r.proposal_id, COUNT(*) AS total FROM EventProposalRevision r "
            "JOIN EventProposal p ON p.proposalID = r.proposal_id "
            "WHERE p.club_id = ? GROUP BY r.proposal_id", (club_id,))
        return {row["proposal_id"]: row["total"] for row in rows}

    def withdraw(self, proposal_id, check):
        with self.transaction() as conn:
            check(self.get_by_id(proposal_id, conn=conn))
            conn.execute(
                "UPDATE EventProposal SET status = 'WITHDRAWN' WHERE proposalID = ?",
                (proposal_id,))

    def approve_and_commit_event(self, proposal_id, admin_id, check, create_event, audit):
        with self.transaction() as conn:
            proposal = self.get_by_id(proposal_id, conn=conn)
            check(conn, proposal)
            event_id = create_event(conn, proposal)
            conn.execute(
                "UPDATE EventProposal SET status = 'APPROVED', admin_id = ?, event_id = ? "
                "WHERE proposalID = ?", (admin_id, event_id, proposal_id))
            audit(conn, proposal, event_id)
            return event_id

    def reject_with_feedback(self, proposal_id, admin_id, feedback, check, audit):
        with self.transaction() as conn:
            check(self.get_by_id(proposal_id, conn=conn))
            conn.execute(
                "UPDATE EventProposal SET status = 'REJECTED', admin_id = ?, adminFeedback = ? "
                "WHERE proposalID = ?", (admin_id, feedback, proposal_id))
            audit(conn)


__all__ = [
    "VenueRepository",
    "EventRepository",
    "EventRegistrationRepository",
    "EventWaitlistRepository",
    "BookmarkRepository",
    "EventProposalRepository",
]
