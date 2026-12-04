# ============================================================================
# Zewail Pulse — EventController Flask Blueprint Template (FR-05, FR-06, FR-07, FR-08)
# Reference: SDD Table 4.1, Figure 4.2, Figure 4.3 & SRS FR-05..FR-08
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-49] GET /api/events & GET /api/events/<event_id> — Discovery & Derived Capacity (FR-05, FR-06)
# What needs to be built here:
# - GET /api/events (public Student & Visitor access): parse query params
#   (q, category, major, date_from, date_to, only_open), call Event.listEvents(...),
#   and return event list with derived availableSeats and Open/Full badge.
# - GET /api/events/<int:event_id> (public): call Event.getById(event_id); return 404 if missing,
#   include derived remaining capacity, Venue details, "University Administration" host when club_id is NULL,
#   and current student's registration/ticket/bookmark state if logged in.

# [PH-50] POST & DELETE /api/events/<event_id>/register — Atomic Booking & Withdrawal (FR-07, NFR-5)
# What needs to be built here:
# - POST /api/events/<int:event_id>/register (@require_student): call EventRegistration.create(studentID, event_id).
#   Map EventFullError -> 409 "Event Full", DuplicateRegistrationError -> 409 "Already registered",
#   and success -> 201 Created with {ticketCode, remainingSeats}.
#   Also if event starts < 24 hours from now, trigger immediate reminder email via EmailService (FR-08).
# - DELETE /api/events/<int:event_id>/register (@require_student): call EventRegistration.withdraw(studentID, event_id)
#   to set status='CANCELLED' and return 200 OK with updated available capacity.

# [PH-51] GET & PATCH /api/events/<event_id>/roster — Officer Attendance Check-In (FR-07)
# What needs to be built here:
# - GET /api/events/<int:event_id>/roster (@require_student): verify user is an active officer of the event's host club
#   (or ADMIN for official events), call EventRegistration.getRosterForEvent(event_id), and return attendee list.
# - PATCH /api/events/<int:event_id>/roster/<int:reg_id> (@require_student): verify officer authorization,
#   validate attendanceStatus in ('PRESENT', 'ABSENT'), call EventRegistration.markAttendance(), return 200 OK.

# [PH-52] Bookmark Toggle & Background 24-Hour Reminder Dispatcher (FR-08)
# What needs to be built here:
# - POST /api/events/<int:event_id>/bookmark (@require_student): call Bookmark.toggle(studentID, event_id)
#   and return 200 OK with {bookmarked: True/False}.
# - sendDueReminders(): static/module controller function invoked by src/services/scheduler.py (SDD Table 4.1).
#   Query Event.getEventsDueForReminder(now + 23h50m, now + 24h10m), gather registered attendee emails
#   and un-notified bookmarker emails (Bookmark.getPendingReminderTargets), dispatch emails via EmailService,
#   and call Bookmark.markReminderSent(event_id) to prevent duplicate sends.

from flask import Blueprint, jsonify, request, session
from datetime import datetime, timedelta, timezone
from typing import  Dict, List, Optional

from models.bookmark import Bookmark
from models.event import Event, EventNotFoundError
from models.event_registration import (
    DuplicateRegistrationError,
    EventFullError,
    EventRegistration,
    InvalidAttendanceStatusError,
    RegistrationNotFoundError
)
from models.membership import Membership
from services.email_service import EmailService

event_bp = Blueprint("events", __name__, url_prefix="/api/events")

# [PH-49] GET /api/events & GET /api/events/<event_id> — Discovery & Derived Capacity (FR-05, FR-06)
@event_bp.get("")
def list_events():
    search = request.args.get("q")
    category = request.args.get("category")
    major = request.args.get("major")
    date_from = request.args.get("date_from")
    date_to = request.args.get("date_to")
    
    events = Event.listEvents(
        search=search,
        category=category,
        major=major,
        date_from=date_from,
        date_to=date_to
    )

    student_id = session.get("studentID") if session.get("role") == "STUDENT" else None
    if student_id:
        bookmarked_ids = {b["eventID"] for b in Bookmark.listByStudent(student_id)}
        for ev in events:
            reg = EventRegistration.getStudentRegistration(student_id, ev["eventID"])
            ev["isRegistered"] = reg is not None
            ev["ticketCode"] = reg["ticketCode"] if reg else None
            ev["isBookmarked"] = ev["eventID"] in bookmarked_ids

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
    else:
        event_data["isRegistered"] = False
        event_data["ticketCode"] = None
        event_data["attendanceStatus"] = None
        event_data["isBookmarked"] = False

    return jsonify(event_data), 200

# [PH-50] POST & DELETE /api/events/<event_id>/register — Atomic Booking & Withdrawal (FR-07, NFR-5)
@event_bp.post("/<int:event_id>/register")
def register_for_event(event_id: int):
    student_id = session["studentID"]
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

@event_bp.delete("/<int:event_id>/register")
def withdraw_from_event(event_id: int):
    student_id = session["studentID"]
    try:
        result = EventRegistration.withdraw(student_id, event_id)
    except EventNotFoundError:
        return jsonify({"error": "Event not found."}), 404
    except RegistrationNotFoundError:
        return jsonify({"error": "No active registration found for this event."}), 404

    return jsonify(
        {
            "message": "Registration cancelled.",
            "remainingSeats": result["remainingSeats"],
            "status": result["status"],
        }
    ), 200

# [PH-51] GET & PATCH /api/events/<event_id>/roster — Officer Attendance Check-In (FR-07)
@event_bp.get("/<int:event_id>/roster")
def get_event_roster(event_id: int):
    event_data = Event.getById(event_id)
    if event_data is None or event_data.get("approvalStatus") != "APPROVED":
        return jsonify({"error": "Event not found."}), 404

    roster = EventRegistration.getRosterForEvent(event_id)
    return jsonify({"eventID": event_id, "roster": roster}), 200

@event_bp.patch("/<int:event_id>/roster/<int:reg_id>")
def update_attendee_checkin(event_id: int, reg_id: int):
    event_data = Event.getById(event_id)
    if event_data is None or event_data.get("approvalStatus") != "APPROVED":
        return jsonify({"error": "Event not found."}), 404

    payload = request.get_json(silent=True) or {}
    attendance_status = payload.get("attendanceStatus")
    try:
        updated = EventRegistration.markAttendance(event_id, reg_id, attendance_status)
    except InvalidAttendanceStatusError as exc:
        return jsonify({"error": str(exc)}), 400
    except RegistrationNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify({"message": "Attendance updated.", "registration": updated}), 200

# [PH-52] Bookmark Toggle & Background 24-Hour Reminder Dispatcher (FR-08)
@event_bp.post("/<int:event_id>/bookmark")
def toggle_event_bookmark(event_id: int):
    student_id = session["studentID"]
    try:
        result = Bookmark.toggle(student_id, event_id)
    except EventNotFoundError:
        return jsonify({"error": "Event not found."}), 404

    return jsonify(result), 200

def sendDueReminders(now: Optional[datetime] = None) -> Dict[str, int]:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is not None:
        current = current.replace(tzinfo=None)

    window_start = current + timedelta(hours=23, minutes=50)
    window_end = current + timedelta(hours=24, minutes=10)
    due_events = Event.getEventsDueForReminder(window_start, window_end)

    emails_sent = 0
    for event_data in due_events:
        event_id = int(event_data["eventID"])
        registered_emails = EventRegistration.getRecipientsForEvent(event_id)
        bookmark_emails = Bookmark.getPendingReminderTargets(event_id)
        recipients: List[str] = sorted(set(registered_emails) | set(bookmark_emails))

        for recipient in recipients:
            EmailService.send_event_reminder_email(recipient, event_data)
            emails_sent += 1

        Bookmark.markReminderSent(event_id)

    return {"eventsProcessed": len(due_events), "emailsSent": emails_sent}

class EventController:
    sendDueReminders = staticmethod(sendDueReminders)
