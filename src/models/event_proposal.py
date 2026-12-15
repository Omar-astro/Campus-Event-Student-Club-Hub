"""
=========================================================================
[P5-19] Model: EventProposal (FR-16 — Proposals & FR-17 — Admin Review)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS FR-16, UC-16, FR-17, UC-20 & SDD Fig 4.6, Fig 4.7):
- Table: EventProposal (proposalID, club_id, venue_id, admin_id, event_id, title, description,
  category, requestedDate, startTime, endTime, expectedAttendance, status, adminFeedback, submittedAt)
- Valid statuses: 'PENDING', 'APPROVED', 'REJECTED', 'WITHDRAWN'
- Class: EventProposal
  Methods to implement:
  1. submit(club_id, venue_id, title, description, category, requested_date, start_time, end_time,
            expected_attendance):
     - Validate required fields, start_time < end_time, expected_attendance > 0.
     - Enforce Venue.checkCapacity(venue_id, expected_attendance) (capacity <= seatingCapacity).
     - Inside write_transaction() (BEGIN IMMEDIATE — critical for NFR-5 simultaneous proposal lock!):
       a. Call Venue.isAvailable(venue_id, requested_date, start_time, end_time, conn=conn)
          checking BOTH Event (approvalStatus='APPROVED') AND EventProposal (status='PENDING').
       b. If conflict exists, raise VenueConflictError carrying Venue.suggestOpenSlots(...) so
          controller returns HTTP 409 with conflicting booking info & suggested open slots.
       c. If clear, INSERT EventProposal with status='PENDING' (creating provisional venue hold).
  2. withdraw(proposal_id, club_id):
     - Permitted ONLY while status == 'PENDING' (before admin review).
     - Inside write_transaction(), set status='WITHDRAWN' (immediately releasing provisional venue hold).
  3. listByClub(club_id) & listPending(status=None) & getById(proposal_id):
     - Join Venue (buildingName, roomNumber, seatingCapacity) and Club (name).
  4. approve(proposal_id, admin_id, admin_user_id, ip_address=None):  [Used by FR-17 AdminController]
     - Inside single write_transaction() (SDD Fig 4.7):
       a. Verify proposal exists and status == 'PENDING' (raise ConflictError if already decided).
       b. Re-verify Venue.checkCapacity and ensure no conflicting APPROVED event exists.
       c. Call Event.createFromProposal(conn, proposal) -> returns new eventID.
       d. UPDATE EventProposal SET status='APPROVED', admin_id=?, event_id=? WHERE proposalID=?.
       e. Record immutable AuditLog ('PROPOSAL_APPROVED', f'EventProposal:{proposal_id}', ...).
       f. Return updated proposal + created event dict (controller notifies club officers via EmailService).
  5. reject(proposal_id, admin_id, admin_user_id, feedback, ip_address=None):  [Used by FR-17]
     - Require non-empty mandatory adminFeedback (raise ValueError if blank).
     - Inside write_transaction(), verify status == 'PENDING', set status='REJECTED',
       admin_id=?, adminFeedback=? (provisional venue hold is immediately released!).
     - Record AuditLog ('PROPOSAL_REJECTED', ...).
=========================================================================
"""
