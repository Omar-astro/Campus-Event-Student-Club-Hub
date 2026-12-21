from datetime import datetime, timedelta, timezone
from typing import Dict, Optional
from flask import Blueprint, current_app, jsonify, request, session
from src.models.bookmark import Bookmark
from src.models.event import Event, EventNotFoundError
from src.models.event_registration import (
    DuplicateRegistrationError,
    EventFullError,
    EventRegistration,
    InvalidAttendanceStatusError,
    RegistrationNotFoundError,
)

try:
    from src.models.membership import Membership
except ImportError:
    Membership = None

try:
    from src.services.email_service import EmailService
except ImportError:
    EmailService = None

event_bp = Blueprint("events", __name__, url_prefix="/api/events")


def _get_authenticated_student():
    """Verify the current Flask session belongs to an authenticated student."""
    if not session.get("userID") and not session.get("studentID"):
        return None, (jsonify({"error": "Authentication required."}), 401)
    if session.get("role") != "STUDENT" or not session.get("studentID"):
        return None, (jsonify({"error": "Student account required."}), 403)
    return session["studentID"], None


def _is_club_officer(student_id: Optional[str], club_id: Optional[int]) -> bool:
    """Check active officer status via Membership model (or Event fallback)."""
    if not student_id or club_id is None:
        return False
    if Membership is not None and hasattr(Membership, "isOfficer"):
        return bool(Membership.isOfficer(student_id, club_id))
    return Event.isClubOfficer(student_id, club_id)


def _require_event_officer(event_id: int):
    """Authorize an active host-club officer, or an ADMIN for official events only."""
    event_data = Event.getById(event_id)
    if event_data is None or event_data.get("approvalStatus") != "APPROVED":
        return None, (jsonify({"error": "Event not found."}), 404)

    role = session.get("role")
    user_id = session.get("userID")
    student_id = session.get("studentID")

    if not user_id and not student_id:
        return None, (jsonify({"error": "Authentication required."}), 401)

    club_id = event_data.get("club_id")

    if club_id is None:
        if role == "ADMIN" and user_id:
            return event_data, None
        return None, (
            jsonify({"error": "Forbidden: ADMIN access is required for official events."}),
            403,
        )

    if role != "STUDENT" or not student_id:
        return None, (
            jsonify({"error": "Forbidden: active host club officer role required."}),
            403,
        )

    if not _is_club_officer(student_id, club_id):
        return None, (
            jsonify({"error": "Forbidden: active host club officer role required."}),
            403,
        )

    return event_data, None

@event_bp.get("")
def list_events():
    search = request.args.get("q")
    category = request.args.get("category")
    major = request.args.get("major")
    date_from = request.args.get("date_from")
    date_to = request.args.get("date_to")
    only_open = request.args.get("only_open", "false")

    events = Event.listEvents(
        search=search,
        category=category,
        major=major,
        date_from=date_from,
        date_to=date_to,
        only_open=only_open,
    )

    student_id = session.get("studentID") if session.get("role") == "STUDENT" else None
    if student_id:
        bookmarked_ids = {b["eventID"] for b in Bookmark.listByStudent(student_id)}
        for ev in events:
            reg = EventRegistration.getStudentRegistration(student_id, ev["eventID"])
            ev["isRegistered"] = reg is not None
            ev["ticketCode"] = reg["ticketCode"] if reg else None
            ev["isBookmarked"] = ev["eventID"] in bookmarked_ids
    else:
        for ev in events:
            ev["isRegistered"] = False
            ev["ticketCode"] = None
            ev["isBookmarked"] = False

    return jsonify({"events": events, "total": len(events)}), 200

@event_bp.get("/<int:event_id>")
def get_event_detail(event_id: int):
    event_data = Event.getById(event_id)
    if event_data is None or event_data.get("approvalStatus") != "APPROVED":
        return jsonify({"error": "Event not found."}), 404

    student_id = session.get("studentID") if session.get("role") == "STUDENT" else None
    if student_id:
        reg = EventRegistration.getStudentRegistration(student_id, event_id)
        event_data["isRegistered"] = reg is not None
        event_data["ticketCode"] = reg["ticketCode"] if reg else None
        event_data["attendanceStatus"] = reg["attendanceStatus"] if reg else None
        event_data["isBookmarked"] = Bookmark.isBookmarked(student_id, event_id)
        event_data["isOfficer"] = _is_club_officer(student_id, event_data.get("club_id"))
    else:
        event_data["isRegistered"] = False
        event_data["ticketCode"] = None
        event_data["attendanceStatus"] = None
        event_data["isBookmarked"] = False
        event_data["isOfficer"] = False

    return jsonify(event_data), 200

@event_bp.post("/<int:event_id>/register")
def register_for_event(event_id: int):
    student_id, auth_error = _get_authenticated_student()
    if auth_error is not None:
        return auth_error

    try:
        registration = EventRegistration.create(student_id, event_id)
    except EventNotFoundError:
        return jsonify({"error": "Event not found."}), 404
    except DuplicateRegistrationError:
        return jsonify({"error": "Already registered"}), 409
    except EventFullError:
        return jsonify({"error": "Event Full"}), 409

    return jsonify(
        {
            "message": "Registration confirmed.",
            "ticketCode": registration["ticketCode"],
            "remainingSeats": registration["remainingSeats"],
            "registration": registration,
        }
    ), 201

def _notify_promoted(promoted, event_id):
    """FR-21: email the promoted student. The seat is already committed, so never fail here."""
    if not promoted or EmailService is None:
        return
    try:
        title = Event.getById(event_id)["title"]
        EmailService.get_adapter().send(
            promoted["email"],
            f"You got a seat: {title}",
            f"A seat opened up and you are now registered for {title}.\n"
            f"Your ticket code: {promoted['ticketCode']}",
        )
    except Exception:
        current_app.logger.exception("Waitlist promotion email failed for event %s", event_id)

@event_bp.delete("/<int:event_id>/register")
def withdraw_from_event(event_id: int):
    student_id, auth_error = _get_authenticated_student()
    if auth_error is not None:
        return auth_error

    try:
        result = EventRegistration.withdraw(student_id, event_id)
    except EventNotFoundError:
        return jsonify({"error": "Event not found."}), 404
    except RegistrationNotFoundError:
        return jsonify({"error": "No active registration found for this event."}), 404

    _notify_promoted(result.get("promoted"), event_id)

    return jsonify(
        {
            "message": "Registration cancelled.",
            "remainingSeats": result["remainingSeats"],
            "status": result["status"],
        }
    ), 200

@event_bp.get("/<int:event_id>/roster")
def get_event_roster(event_id: int):
    _, guard_error = _require_event_officer(event_id)
    if guard_error is not None:
        return guard_error

    roster = EventRegistration.getRosterForEvent(event_id)
    return jsonify({"eventID": event_id, "roster": roster}), 200

@event_bp.patch("/<int:event_id>/roster/<int:reg_id>")
def update_attendee_checkin(event_id: int, reg_id: int):
    _, guard_error = _require_event_officer(event_id)
    if guard_error is not None:
        return guard_error
    payload = request.get_json(silent=True) or {}
    attendance_status = payload.get("attendanceStatus")
    try:
        updated = EventRegistration.markAttendance(event_id, reg_id, attendance_status)
    except InvalidAttendanceStatusError as exc:
        return jsonify({"error": str(exc)}), 400
    except RegistrationNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify({"message": "Attendance updated.", "registration": updated}), 200

@event_bp.post("/<int:event_id>/bookmark")
def toggle_event_bookmark(event_id: int):
    student_id, auth_error = _get_authenticated_student()
    if auth_error is not None:
        return auth_error
    try:
        result = Bookmark.toggle(student_id, event_id)
    except EventNotFoundError:
        return jsonify({"error": "Event not found."}), 404

    return jsonify(result), 200

def sendDueReminders(now: Optional[datetime] = None) -> Dict[str, int]:
    """Dispatch each 24-hour reminder once; failed deliveries remain eligible for retry."""
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is not None:
        current = current.astimezone(timezone.utc).replace(tzinfo=None)

    window_start = current + timedelta(hours=23, minutes=50)
    window_end = current + timedelta(hours=24, minutes=10)
    due_events = Event.getEventsDueForReminder(window_start, window_end)

    emails_sent = 0
    for event_data in due_events:
        event_id = int(event_data["eventID"])
        bookmark_emails = set(Bookmark.getPendingReminderTargets(event_id))
        registered_emails = set(EventRegistration.getRecipientsForEvent(event_id))
        recipients = sorted(bookmark_emails | registered_emails)

        if EmailService is None or not hasattr(EmailService, "send_event_reminder_email"):
            continue

        for recipient in recipients:
            if Event.hasRecipientReminderBeenDispatched(event_id, recipient):
                continue
            try:
                result = EmailService.send_event_reminder_email(recipient, event_data)
                if result is False:
                    continue
                Event.recordRecipientReminderDispatched(event_id, recipient)
                emails_sent += 1
            except Exception:
                continue
        for recipient in bookmark_emails:
            if Event.hasRecipientReminderBeenDispatched(event_id, recipient):
                Bookmark.markReminderSentForRecipient(event_id, recipient)

    return {"eventsProcessed": len(due_events), "emailsSent": emails_sent}

class EventController:
    sendDueReminders = staticmethod(sendDueReminders)