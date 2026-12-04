# ============================================================================
# Zewail Pulse — Membership Domain Model Template (FR-10, FR-11, FR-12)
# Reference: SDD Figure 4.2, Figure 4.5 & Section 4.4.3 (Table: Membership)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-59] Club Membership Application Submission & Duplicate Guard (FR-10)
# What needs to be built here:
# - Define class Membership with attributes: membershipID, student_id, club_id, officerRoleTitle,
#   committeeAssigned, committeePreference, statement, status ('PENDING'/'ACTIVE'/'REJECTED'/'INACTIVE'),
#   joinDate, reviewNote.
# - apply(student_id, club_id, committee_preference, statement):
#   1) Verify Club exists and recruitmentStatus != 'CLOSED' (reject CLOSED with 400/403);
#   2) Check student has no existing ACTIVE or PENDING membership for club_id (duplicate guard -> 409);
#   3) If Club.recruitmentStatus == 'OPEN', insert with status='ACTIVE' and joinDate=today;
#   4) If Club.recruitmentStatus == 'BY_APPLICATION', insert with status='PENDING'.

# [PH-60] Officer Review Queue & Atomic Decision Locking (FR-11, NFR-5)
# What needs to be built here:
# - isOfficer(student_id, club_id): return True if ACTIVE membership exists with non-null officerRoleTitle.
# - getPendingQueue(club_id): fetch all PENDING applications joined with Student name, major, cohortYear, email.
# - decide(membership_id, club_id, decision, committee_assigned=None, review_note=None):
#   inside write_transaction (BEGIN IMMEDIATE):
#   1) SELECT status for membership_id AND club_id;
#   2) If status != 'PENDING', rollback and raise AlreadyProcessedError (maps to HTTP 409 per Figure 4.5);
#   3) If decision == 'APPROVE', set status='ACTIVE', committeeAssigned, joinDate=today;
#   4) If decision == 'REJECT', set status='REJECTED', reviewNote=review_note; commit and return applicant info.

# [PH-61] Member Offboarding, Departure & Leadership Handover Invariants (FR-12)
# What needs to be built here:
# - leave(student_id, club_id): inside write_transaction, check if student is an active officer;
#   if they are the SOLE remaining active officer (COUNT(active officers) <= 1), abort and raise
#   SoleOfficerInvariantError ("Cannot leave: at least one active officer must remain assigned to the club");
#   otherwise set status='INACTIVE' and clear officerRoleTitle.
# - offboardMember(acting_president_id, club_id, target_student_id, ip_address): verify acting student is President,
#   prevent self-offboard if sole officer, set target status='INACTIVE', and write AuditLog ('MEMBER_OFFBOARDED').
# - transferRole(outgoing_officer_id, club_id, successor_student_id, new_role_title, ip_address):
#   inside write_transaction, verify successor holds ACTIVE membership in club_id, reassign officerRoleTitle
#   from outgoing officer to successor, and record AuditLog ('LEADERSHIP_HANDOVER').
