"""
=========================================================================
[P5-28] Automated Tests: Event Proposals, Venue Conflicts & Club Charters
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
Covers: FR-16, FR-18, NFR-5
=========================================================================
Test cases to implement using pytest + conftest.py client fixture:
1. FR-16 Event Proposals & Venue Conflict Engine:
   - Officer submits clean proposal for open venue slot -> 201 PENDING (provisional hold created).
   - Proposal overlapping an existing APPROVED Event -> 409 Conflict with suggested open slots.
   - Proposal overlapping an existing PENDING EventProposal -> 409 Conflict (provisional lock enforced).
   - Expected attendance > Venue.seatingCapacity -> 400 Bad Request.
   - Officer withdraws PENDING proposal -> 200 WITHDRAWN and slot immediately becomes available again.
   - Concurrent/simultaneous proposal submission for identical room+slot -> exactly 1 succeeds (201),
     second receives 409 Conflict (NFR-5).
2. FR-18 Club Charter Applications:
   - Authenticated student submits valid charter packet (unique name, valid @zewailcity.edu.eg advisor email,
     valid constitution URL) -> 201 PENDING.
   - Duplicate name matching an active Club -> 409 Conflict.
   - Duplicate name matching another PENDING ClubCharterRequest -> 409 Conflict.
   - Invalid faculty advisor email (non-university domain) -> 400 Bad Request.
   - Founder resubmits a REVISION_REQUESTED charter -> status resets to PENDING.
=========================================================================
"""
