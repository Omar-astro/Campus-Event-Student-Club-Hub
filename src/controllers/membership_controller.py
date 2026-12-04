# ============================================================================
# Zewail Pulse — MembershipController Flask Blueprint Template (FR-10, FR-11, FR-12)
# Reference: SDD Table 4.1, Figure 4.2, Figure 4.5 & SRS FR-10..FR-12
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-63] POST /api/clubs/<club_id>/apply — Membership Application Submission (FR-10)
# What needs to be built here:
# - @require_student: parse JSON (committeePreference, statement), validate non-empty statement.
# - Call Membership.apply(studentID, club_id, committeePreference, statement).
# - Map CLOSED club -> 403 Forbidden, duplicate PENDING/ACTIVE -> 409 Conflict,
#   OPEN auto-admission -> 201 Created (status='ACTIVE'), BY_APPLICATION -> 201 Created (status='PENDING').

# [PH-64] Officer Application Queue & Atomic Decision Review (FR-11, NFR-5)
# What needs to be built here:
# - GET /api/clubs/<int:club_id>/applications (@require_club_officer): call Membership.getPendingQueue(club_id)
#   and return list of PENDING applications with applicant info and statements.
# - PATCH /api/memberships/<int:membership_id>/decision (@require_student): verify current student is an officer
#   of the target membership's club, validate decision in ('APPROVE', 'REJECT'), optional reviewNote & committeeAssigned.
# - Call Membership.decide(...) inside BEGIN IMMEDIATE transaction; map AlreadyProcessedError -> 409
#   "Application already processed" (Figure 4.5); on success send notice via EmailService and return 200 OK.

# [PH-65] Voluntary Departure, Offboarding & Leadership Handover (FR-12)
# What needs to be built here:
# - POST /api/clubs/<int:club_id>/leave (@require_student): call Membership.leave(studentID, club_id);
#   map SoleOfficerInvariantError -> 409 Conflict ("Cannot leave: at least one active officer must remain...").
# - POST /api/clubs/<int:club_id>/offboard/<string:target_student_id> (@require_club_officer):
#   verify caller holds 'President' role, call Membership.offboardMember(..., ip_address=request.remote_addr)
#   which sets status='INACTIVE' and writes AuditLog.
# - POST /api/clubs/<int:club_id>/handover (@require_club_officer): parse {successorStudentID, roleTitle},
#   verify caller holds the role being transferred (e.g., President), call Membership.transferRole(...)
#   which reassigns officerRoleTitle and records AuditLog ('LEADERSHIP_HANDOVER').
