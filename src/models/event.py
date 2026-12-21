from datetime import datetime

from src.models.audit_log import AuditLog
from src.models.venue import Venue
from src.repositories.event_repository import EventRepository

_events = EventRepository()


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
        rows = _events.list_filtered(
            search=(search or "").strip(),
            category=(category or "").strip(),
            major=(major or "").strip(),
            date_from=date_from,
            date_to=date_to,
            only_open=cls._normalize_bool(only_open),
        )
        events = [cls._row_to_dict(r) for r in rows]
        for event in events:
            cls._validate_capacity(event)
        return events

    @classmethod
    def getById(cls, event_id):
        """Fetch a single event with venue, host, and derived capacity details."""
        event = cls._row_to_dict(_events.get_detail_with_capacity(event_id, public_only=True))
        cls._validate_capacity(event)
        return event

    @staticmethod
    def getAvailableCapacity(event_id, conn=None):
        """Compute remaining seats for an approved event."""
        data = _events.count_active_registrations(event_id, conn=conn)
        if not data or data["approvalStatus"] != "APPROVED":
            raise EventNotFoundError("Event not found")
        if data["capacity"] > data["seatingCapacity"]:
            raise ValueError("Event capacity cannot exceed venue seating capacity")
        return int(data["capacity"] - data["registeredCount"])

    @classmethod
    def isFull(cls, event_id, conn=None):
        return cls.getAvailableCapacity(event_id, conn) <= 0

    @classmethod
    def getEventsDueForReminder(cls, window_start, window_end):
        """Return approved events whose start datetime falls within [window_start, window_end]."""
        start, end = (
            value.strftime("%Y-%m-%d %H:%M:%S") if isinstance(value, datetime) else str(value)
            for value in (window_start, window_end)
        )
        return [cls._row_to_dict(r) for r in _events.list_due_for_reminder(start, end)]

    @staticmethod
    def isClubOfficer(student_id, club_id):
        """Check whether a student holds an active officer role for the given club."""
        if not student_id or club_id is None:
            return False
        return _events.is_active_officer(student_id, club_id)

    @staticmethod
    def hasReminderBeenDispatched(event_id):
        """Check AuditLog to prevent duplicate registration reminders in the 24h window."""
        return _events.has_reminder_log(f"Event:{event_id}")

    @staticmethod
    def recordReminderDispatched(event_id, recipient_count):
        """Record that 24-hour reminders were dispatched for this event."""
        _events.insert_reminder_log(
            f"Event:{event_id}", f"Dispatched reminders to {recipient_count} recipients")

    @staticmethod
    def hasRecipientReminderBeenDispatched(event_id, email):
        import hashlib
        key = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()[:16]
        return _events.has_reminder_log(f"Event:{event_id}:{key}")

    @staticmethod
    def recordRecipientReminderDispatched(event_id, email):
        import hashlib
        key = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()[:16]
        _events.insert_reminder_log(f"Event:{event_id}:{key}", f"Reminder sent to {email}")

# =========================================================================
# [P5-30] Phase 5 Event Model Extensions (FR-17 & FR-20)
# Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
# =========================================================================

    @staticmethod
    def _ensure_venue_available(conn, venue_id, event_date, start_time, end_time, exclude_proposal_id=None):
        is_avail, _ = Venue.isAvailable(
            venue_id, event_date, start_time, end_time,
            exclude_proposal_id=exclude_proposal_id, conn=conn,
        )
        if not is_avail:
            raise EventConflictError("Venue is already booked for that date and time window.")

    @staticmethod
    def createFromProposal(conn, proposal):
        """Insert an APPROVED Event inside an active transaction from an approved EventProposal."""
        data = proposal if isinstance(proposal, dict) else (
            dict(proposal) if hasattr(proposal, "keys") else vars(proposal))
        return _events.create_from_proposal(data, conn)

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
        with _events.transaction() as conn:
            cls._ensure_venue_available(conn, venue_id, event_date, start_time, end_time)
            event_id = _events.create_official(
                conn, venue_id, clean_title, description, category, major_focus,
                event_date, start_time, end_time, capacity)
            AuditLog.record(
                user_id=admin_user_id,
                action_type="OFFICIAL_EVENT_PUBLISHED",
                target_entity=f"Event:{event_id}",
                details=f"Published official event '{clean_title}' on {event_date}",
                ip_address=ip_address,
                conn=conn,
            )
            return cls._row_to_dict(_events.get_detail_with_capacity(event_id, conn=conn))

    @classmethod
    def cancel(cls, event_id, admin_user_id, reason=None, ip_address=None):
        """Cancel an approved event, log AuditLog, and return (event_dict, recipient_emails)."""
        with _events.transaction() as conn:
            existing = _events.get_status(event_id, conn=conn)
            if existing is None:
                raise EventNotFoundError("Event not found")
            if existing["approvalStatus"] == "CANCELLED":
                raise EventConflictError("Event is already cancelled.")

            _events.mark_cancelled(event_id, conn=conn)
            recipient_emails = _events.list_cancellation_recipients(event_id, conn=conn)

            clean_reason = reason.strip() if isinstance(reason, str) and reason.strip() else "Administrative cancellation"
            AuditLog.record(
                user_id=admin_user_id,
                action_type="EVENT_CANCELLED",
                target_entity=f"Event:{event_id}",
                details=f"Cancelled '{existing['title']}': {clean_reason}",
                ip_address=ip_address,
                conn=conn,
            )
            row = _events.get_detail_with_capacity(event_id, conn=conn)
            return cls._row_to_dict(row), recipient_emails
