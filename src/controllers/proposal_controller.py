"""
=========================================================================
[P5-21] Controller: ProposalController (FR-16 — Event Proposals & Conflicts)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS FR-16, UC-16 & SDD Table 4.1 / Fig 4.6):
- Blueprint: proposal_bp = Blueprint("proposals", __name__, url_prefix="/api")
- Endpoints to implement:
  1. GET /api/venues
     - Returns all campus venues with seatingCapacity via Venue.listAll() for proposal dropdowns.
  2. POST /api/proposals/check-conflict  [@require_student]
     - Body: {venue_id, requestedDate, startTime, endTime, expectedAttendance}
     - Calls Venue.checkCapacity() and Venue.isAvailable().
     - Returns 200 OK: {available: bool, conflicts: [...], suggestedSlots: [...]}.
  3. POST /api/clubs/<int:club_id>/proposals  [@require_club_officer]
     - Body: {venue_id, title, description, category, requestedDate, startTime, endTime, expectedAttendance}
     - Calls EventProposal.submit() inside BEGIN IMMEDIATE transaction (SDD Fig 4.6).
     - On conflict: returns 409 Conflict with {error, conflicts, suggestedSlots}.
     - On capacity violation: returns 400 Bad Request.
     - On success: returns 201 Created with provisional-hold proposal dict.
  4. GET /api/clubs/<int:club_id>/proposals  [@require_club_officer]
     - Calls EventProposal.listByClub(club_id); returns 200 OK with club's proposals & adminFeedback.
  5. DELETE /api/clubs/<int:club_id>/proposals/<int:proposal_id>  [@require_club_officer]
     - Withdraws a PENDING proposal via EventProposal.withdraw(), immediately releasing the
       provisional venue hold (UC-16 Ext 4a). Returns 200 OK or 409 if already reviewed.
=========================================================================
"""
