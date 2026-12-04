# ============================================================================
# Zewail Pulse — EventRegistration Domain Model Template (FR-07)
# Reference: SDD Figure 4.2, Figure 4.3 & Section 4.4.3 (Table: EventRegistration)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-45] Atomic Seat Registration, Digital Ticket Generation & Withdrawal (FR-07, NFR-5)
# What needs to be built here:
# - Define class EventRegistration with attributes: registrationID, student_id, event_id,
#   registrationDate, status ('REGISTERED'/'CANCELLED'), attendanceStatus ('PRESENT'/'ABSENT'),
#   ticketCode, checkedInAt.
# - generateTicketCode(): produce unique alphanumeric pass (e.g., 'ZP-XXXX-XXXX', max 32 chars).
# - create(student_id, event_id): inside write_transaction (BEGIN IMMEDIATE):
#   1) Check Event exists and approvalStatus == 'APPROVED';
#   2) Check student does not already have an active REGISTERED row for event_id;
#   3) Recompute available = Event.capacity - COUNT(active REGISTERED rows);
#   4) If available <= 0, rollback and raise EventFullError (maps to HTTP 409);
#   5) Insert EventRegistration with unique ticketCode and commit; return registration + remaining seats.
# - withdraw(student_id, event_id): inside write_transaction, update active row status to 'CANCELLED'
#   to immediately restore available capacity (Scenario 7.2).

# [PH-46] Event Roster Query & Officer Attendance Check-In (FR-07)
# What needs to be built here:
# - getRosterForEvent(event_id): return all REGISTERED attendees joined with Student details
#   (studentID, fullName, major, ticketCode, attendanceStatus, checkedInAt).
# - markAttendance(event_id, registration_id, attendance_status): validate status in ('PRESENT', 'ABSENT'),
#   update attendanceStatus and set checkedInAt = UTC timestamp when 'PRESENT' (or NULL if reverted).
# - getRecipientsForEvent(event_id): return distinct student emails with active REGISTERED status (for FR-08 alerts).
