import secrets
import sqlite3
from datetime import datetime, timezone
from src.db import get_db_connection, write_transaction
from src.models.event import EventNotFoundError

class EventFullError(Exception):
    """Raised when an event has zero available seats."""

class DuplicateRegistrationError(Exception):
    """Raised when a student already holds an active registration for an event."""

class RegistrationNotFoundError(LookupError):
    """Raised when an expected active registration does not exist."""

class InvalidAttendanceStatusError(ValueError):
    """Raised when attendance status is not PRESENT or ABSENT."""

class EventRegistration:
    def __init__(
        self,
        registrationID=None,
        student_id=None,
        event_id=None,
        registrationDate=None,
        status="REGISTERED",
        attendanceStatus="ABSENT",
        ticketCode=None,
        checkedInAt=None
    ):
        self.registrationID = registrationID
        self.student_id = student_id
        self.event_id = event_id
        self.registrationDate = registrationDate
        self.status = status
        self.attendanceStatus = attendanceStatus
        self.ticketCode = ticketCode
        self.checkedInAt = checkedInAt

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def generateTicketCode():
        first = secrets.token_hex(2).upper()
        second = secrets.token_hex(2).upper()
        return f"ZP-{first}-{second}"

    @staticmethod
    def _registration_to_dict(row):
        if row is None:
            return None
        return {
            "registrationID": row["registrationID"],
            "student_id": row["student_id"],
            "event_id": row["event_id"],
            "registrationDate": row["registrationDate"],
            "status": row["status"],
            "attendanceStatus": row["attendanceStatus"],
            "ticketCode": row["ticketCode"],
            "checkedInAt": row["checkedInAt"]
        }

    @staticmethod
    def getStudentRegistration(student_id, event_id):
        """Return the student's active registration dict for an event, or None."""
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT *
                FROM EventRegistration
                WHERE student_id = ?
                  AND event_id = ?
                  AND status = 'REGISTERED'
                """,
                (student_id, event_id)
            ).fetchone()
            return EventRegistration._registration_to_dict(row)
        finally:
            conn.close()

    @staticmethod
    def create(student_id, event_id):
        """Atomically book a seat and issue a unique ZP-* digital ticket."""
        with write_transaction() as conn:
            event = conn.execute(
                """
                SELECT eventID, capacity, approvalStatus
                FROM Event
                WHERE eventID = ?
                """,
                (event_id,)
            ).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                raise EventNotFoundError("Event not found")

            existing = conn.execute(
                """
                SELECT registrationID
                FROM EventRegistration
                WHERE student_id = ?
                  AND event_id = ?
                  AND status = 'REGISTERED'
                """,
                (student_id, event_id)
            ).fetchone()
            if existing:
                raise DuplicateRegistrationError(
                    "Student is already registered for this event"
                )

            registered_count = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM EventRegistration
                WHERE event_id = ?
                  AND status = 'REGISTERED'
                """,
                (event_id,)
            ).fetchone()["total"]

            available = event["capacity"] - registered_count
            if available <= 0:
                raise EventFullError("Event Full")

            registration_date = EventRegistration._utc_now()
            registration_id = None

            for attempt in range(5):
                ticket_code = EventRegistration.generateTicketCode()
                try:
                    cursor = conn.execute(
                        """
                        INSERT INTO EventRegistration (
                            student_id,
                            event_id,
                            registrationDate,
                            status,
                            attendanceStatus,
                            ticketCode,
                            checkedInAt
                        )
                        VALUES (?, ?, ?, 'REGISTERED', 'ABSENT', ?, NULL)
                        """,
                        (
                            student_id,
                            event_id,
                            registration_date,
                            ticket_code
                        )
                    )
                    registration_id = cursor.lastrowid
                    break
                except sqlite3.IntegrityError as error:
                    err_text = str(error)
                    if "ticketCode" in err_text:
                        if attempt == 4:
                            raise
                        continue
                    if "EventRegistration.student_id" in err_text:
                        raise DuplicateRegistrationError(
                            "Student is already registered for this event"
                        ) from error
                    raise

            if registration_id is None:
                raise RuntimeError("Could not generate a unique ticket code")

            registration = conn.execute(
                "SELECT * FROM EventRegistration WHERE registrationID = ?",
                (registration_id,)
            ).fetchone()

            result = EventRegistration._registration_to_dict(registration)
            result["remainingSeats"] = available - 1
            return result

    @staticmethod
    def withdraw(student_id, event_id):
        """Cancel an active registration and immediately restore seat capacity."""
        with write_transaction() as conn:
            event = conn.execute(
                """
                SELECT eventID, capacity, approvalStatus
                FROM Event
                WHERE eventID = ?
                """,
                (event_id,)
            ).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                raise EventNotFoundError("Event not found")

            registration = conn.execute(
                """
                SELECT registrationID
                FROM EventRegistration
                WHERE student_id = ?
                  AND event_id = ?
                  AND status = 'REGISTERED'
                """,
                (student_id, event_id)
            ).fetchone()
            if registration is None:
                raise RegistrationNotFoundError(
                    "No active registration found for this event."
                )

            conn.execute(
                """
                UPDATE EventRegistration
                SET status = 'CANCELLED'
                WHERE registrationID = ?
                """,
                (registration["registrationID"],)
            )

            registered_count = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM EventRegistration
                WHERE event_id = ?
                  AND status = 'REGISTERED'
                """,
                (event_id,)
            ).fetchone()["total"]

            return {
                "registrationID": registration["registrationID"],
                "status": "CANCELLED",
                "remainingSeats": event["capacity"] - registered_count
            }

    @staticmethod
    def getRosterForEvent(event_id):
        """Return active registered attendees for officer check-in."""
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT
                    S.studentID,
                    S.fullName,
                    S.major,
                    ER.registrationID,
                    ER.ticketCode,
                    ER.attendanceStatus,
                    ER.checkedInAt
                FROM EventRegistration ER
                JOIN Student S ON ER.student_id = S.studentID
                WHERE ER.event_id = ?
                  AND ER.status = 'REGISTERED'
                ORDER BY S.fullName ASC
                """,
                (event_id,)
            ).fetchall()

            return [
                {
                    "studentID": row["studentID"],
                    "fullName": row["fullName"],
                    "major": row["major"],
                    "registrationID": row["registrationID"],
                    "ticketCode": row["ticketCode"],
                    "attendanceStatus": row["attendanceStatus"],
                    "checkedInAt": row["checkedInAt"]
                }
                for row in rows
            ]
        finally:
            conn.close()

    @staticmethod
    def markAttendance(event_id, registration_id, attendance_status):
        """Update an attendee's check-in status (PRESENT/ABSENT) and return the updated record."""
        if attendance_status not in ("PRESENT", "ABSENT"):
            raise InvalidAttendanceStatusError(
                "Attendance status must be PRESENT or ABSENT"
            )

        checked_in_at = (
            EventRegistration._utc_now()
            if attendance_status == "PRESENT"
            else None
        )
        with write_transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE EventRegistration
                SET attendanceStatus = ?,
                    checkedInAt = ?
                WHERE registrationID = ?
                  AND event_id = ?
                  AND status = 'REGISTERED'
                """,
                (
                    attendance_status,
                    checked_in_at,
                    registration_id,
                    event_id
                )
            )
            if cursor.rowcount == 0:
                raise RegistrationNotFoundError(
                    "Active registration not found for this event."
                )

            updated = conn.execute(
                "SELECT * FROM EventRegistration WHERE registrationID = ?",
                (registration_id,)
            ).fetchone()
            return EventRegistration._registration_to_dict(updated)

    @staticmethod
    def getRecipientsForEvent(event_id):
        """Return distinct emails of all students actively registered for an event."""
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT DISTINCT U.email
                FROM EventRegistration ER
                JOIN Student S ON ER.student_id = S.studentID
                JOIN User U ON S.userID = U.userID
                WHERE ER.event_id = ?
                  AND ER.status = 'REGISTERED'
                ORDER BY U.email
                """,
                (event_id,)
            ).fetchall()

            return [row["email"] for row in rows]
        finally:
            conn.close()