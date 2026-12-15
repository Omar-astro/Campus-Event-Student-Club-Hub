"""
=========================================================================
[P5-32] Controller: AdminController (FR-17, FR-19, FR-20 Governance Console)
Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
=========================================================================
What needs to be built here (per SRS FR-17, FR-19, FR-20 & SDD Fig 4.7, Fig 4.8):
- Blueprint: admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")
- ALL routes MUST be protected by @require_admin (returns 401 if unauthenticated, 403 if STUDENT).
- Endpoints to implement:

  --- FR-17: Event Proposal Review, Master Scheduling & Emergency Cancellation ---
  1. GET /api/admin/proposals?status=PENDING
     - Lists proposals via EventProposal.listPending(status).
  2. POST /api/admin/proposals/<int:proposal_id>/approve
     - Calls EventProposal.approve(proposal_id, admin_id, user_id, request.remote_addr).
     - Commits official Event record on master calendar + AuditLog + notifies club officers via EmailService.
     - Returns 200 OK: {proposal, event}.
  3. POST /api/admin/proposals/<int:proposal_id>/reject
     - Body: {adminFeedback} (MANDATORY; return 400 if empty).
     - Calls EventProposal.reject(...), releasing provisional venue hold + notifies club officers.
  4. POST /api/admin/events/<int:event_id>/cancel
     - Body: {reason} (optional/recommended cancellation notice).
     - Calls Event.cancel(event_id, user_id, reason, request.remote_addr).
     - Dispatches EmailService.send_event_cancellation_email() to ALL registered AND bookmarked students!
     - Returns 200 OK: {event, notifiedCount}.

  --- FR-19: Club Charter Review & Automated Database Activation ---
  5. GET /api/admin/charters?status=PENDING
     - Lists charter packets via ClubCharterRequest.listAll(status).
  6. POST /api/admin/charters/<int:charter_id>/approve
     - Calls ClubCharterRequest.approve(charter_id, admin_id, user_id, request.remote_addr).
     - Atomically creates Club (recruitmentStatus='CLOSED'), promotes founder to President, logs AuditLog,
       and sends approval notification via EmailService.
     - Returns 200 OK: {charter, club, membership}.
  7. POST /api/admin/charters/<int:charter_id>/revision
     - Body: {feedbackNotes} (MANDATORY; return 400 if empty).
     - Sets status='REVISION_REQUESTED' via ClubCharterRequest.requestRevision() + EmailService notice.
  8. POST /api/admin/charters/<int:charter_id>/reject
     - Body: {feedbackNotes} (MANDATORY; return 400 if empty).
     - Sets status='REJECTED' via ClubCharterRequest.reject() + EmailService notice.

  --- FR-20: Platform Governance, Official Events & Content Moderation ---
  9. POST /api/admin/events/official
     - Body: {venue_id, title, description, category, majorFocus, eventDate, startTime, endTime, capacity}
     - Calls Event.createOfficial(...) with club_id=NULL (host displays as "University Administration").
     - Enforces venue capacity & conflict check; logs AuditLog('OFFICIAL_EVENT_PUBLISHED').
  10. GET /api/admin/qa?include_hidden=true&club_id=...
      - Lists Q&A threads across clubs for moderation review.
  11. POST /api/admin/qa/<int:qa_id>/hide
      - Body: {rationale} (mandatory moderation reason).
      - Calls QuestionAnswer.hide(qa_id, user_id, rationale, request.remote_addr) + AuditLog('POST_HIDDEN').
  12. GET /api/admin/admins & DELETE /api/admin/admins/<int:admin_id>
      - Lists admin accounts; DELETE calls WebsiteAdmin.deactivate() enforcing Minimum 1 Active Admin
        invariant (returns 409 "Invariant Violation: Minimum 1 Administrator Required" if sole admin).
  13. GET /api/admin/audit-logs?limit=100&actionType=...
      - Returns immutable AuditLog records via AuditLog.listRecent().
=========================================================================
"""
