import secrets
from datetime import datetime, timezone
from src.models.event import EventNotFoundError
from src.repositories.event_repository import EventRegistrationRepository

_registrations = EventRegistrationRepository()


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
        return EventRegistration._registration_to_dict(
            _registrations.get_student_registration(student_id, event_id))

    @staticmethod
    def create(student_id, event_id):
        """Atomically book a seat and issue a unique ZP-* digital ticket."""
        outcome, result = _registrations.create_atomic_registration(
            student_id, event_id, EventRegistration.generateTicketCode)
        if outcome == "not_found":
            raise EventNotFoundError("Event not found")
        if outcome == "duplicate":
            raise DuplicateRegistrationError("Student is already registered for this event")
        if outcome == "full":
            raise EventFullError("Event Full")
        return result

    @staticmethod
    def withdraw(student_id, event_id):
        """Cancel an active registration and immediately restore seat capacity."""
        from src.models.event_waitlist import EventWaitlist  # avoids a circular import

        outcome, result = _registrations.cancel(
            student_id, event_id,
            on_seat_freed=lambda conn: EventWaitlist.promoteNextInLine(conn, event_id))
        if outcome == "not_found":
            raise EventNotFoundError("Event not found")
        if outcome == "not_registered":
            raise RegistrationNotFoundError("No active registration found for this event.")
        return result

    @staticmethod
    def getRosterForEvent(event_id):
        """Return active registered attendees for officer check-in."""
        return _registrations.list_roster(event_id)

    @staticmethod
    def markAttendance(event_id, registration_id, attendance_status):
        """Update an attendee's check-in status (PRESENT/ABSENT) and return the updated record."""
        if attendance_status not in ("PRESENT", "ABSENT"):
            raise InvalidAttendanceStatusError("Attendance status must be PRESENT or ABSENT")
        checked_in_at = EventRegistration._utc_now() if attendance_status == "PRESENT" else None
        updated = _registrations.update_attendance(
            event_id, registration_id, attendance_status, checked_in_at)
        if updated is None:
            raise RegistrationNotFoundError("Active registration not found for this event.")
        return EventRegistration._registration_to_dict(updated)

    @staticmethod
    def getRecipientsForEvent(event_id):
        """Return distinct emails of all students actively registered for an event."""
        return _registrations.list_registered_emails(event_id)