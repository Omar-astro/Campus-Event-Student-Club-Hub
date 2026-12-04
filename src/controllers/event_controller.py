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
