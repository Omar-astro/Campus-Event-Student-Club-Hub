"""[B2-02a] BONUS 2 (+1.0 Grade): Model EventWaitlist (PROPOSED FR-21), Owner: Abdelrahman Rabee """

from src.models.event import EventNotFoundError
from src.models.event_registration import EventRegistration
from src.repositories.event_repository import (
    EventRegistrationRepository,
    EventRepository,
    EventWaitlistRepository,
)

_events = EventRepository()
_registrations = EventRegistrationRepository()
_waitlist = EventWaitlistRepository()


class WaitlistError(Exception):
    """Join or leave not allowed in the current state (HTTP 409)."""


class EventWaitlist:
    @staticmethod
    def _require_open_event(event_id, conn=None):
        data = _events.count_active_registrations(event_id, conn=conn)
        if not data or data["approvalStatus"] != "APPROVED":
            raise EventNotFoundError("Event not found")
        return data

    @staticmethod
    def _position(student_id, event_id, conn=None):
        queue = _waitlist.list_waiting(event_id, conn=conn)
        return next(
            (n for n, row in enumerate(queue, 1) if row["student_id"] == student_id), None)

    @staticmethod
    def joinWaitlist(student_id, event_id):
        """Join the FIFO queue of a full event and return the 1-based position."""
        with _waitlist.transaction() as conn:
            data = EventWaitlist._require_open_event(event_id, conn=conn)
            if _registrations.get_student_registration(student_id, event_id, conn=conn):
                raise WaitlistError("You are already registered for this event.")
            if _waitlist.find_waiting(student_id, event_id, conn=conn):
                raise WaitlistError("You are already on the waitlist.")
            if data["registeredCount"] < data["capacity"]:
                raise WaitlistError("Event still has open seats. Register instead.")
            _waitlist.insert(student_id, event_id, conn)
            return EventWaitlist._position(student_id, event_id, conn=conn)

    @staticmethod
    def leaveWaitlist(student_id, event_id):
        with _waitlist.transaction() as conn:
            entry = _waitlist.find_waiting(student_id, event_id, conn=conn)
            if entry is None:
                raise WaitlistError("You are not on the waitlist for this event.")
            _waitlist.set_status(entry["waitlistID"], "CANCELLED", conn)

    @staticmethod
    def promoteNextInLine(conn, event_id):
        """Give a free seat to the first waiting student, inside the caller's transaction."""
        data = EventWaitlist._require_open_event(event_id, conn=conn)
        if data["registeredCount"] >= data["capacity"]:
            return None
        for entry in _waitlist.list_waiting(event_id, conn=conn):
            if _registrations.get_student_registration(entry["student_id"], event_id, conn=conn):
                _waitlist.set_status(entry["waitlistID"], "CANCELLED", conn)
                continue
            code = _registrations.insert_promoted(
                entry["student_id"], event_id, EventRegistration.generateTicketCode, conn)
            _waitlist.set_status(entry["waitlistID"], "PROMOTED", conn)
            return {"student_id": entry["student_id"], "email": entry["email"], "ticketCode": code}
        return None

    @staticmethod
    def getQueuePosition(student_id, event_id):
        EventWaitlist._require_open_event(event_id)
        return EventWaitlist._position(student_id, event_id)

    @staticmethod
    def listWaitlistForEvent(event_id):
        return _waitlist.list_waiting(event_id)
