"""
=========================================================================
[P5-20] Model: ClubCharterRequest (FR-18 — Submission & FR-19 — Activation)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS FR-18, UC-18, FR-19, UC-19 & SDD Fig 4.8):
- Table: ClubCharterRequest (charterID, founder_id, admin_id, proposedClubName, category, mission,
  constitutionDocUrl, advisorName, advisorEmail, status, feedbackNotes, submittedAt)
- Valid statuses: 'PENDING', 'APPROVED', 'REVISION_REQUESTED', 'REJECTED'
  (NOTE: Add 'REVISION_REQUESTED' to schema.sql CHECK constraint in [P5-01]!)
- Class: ClubCharterRequest
  Methods to implement:
  1. checkNameAvailable(proposed_name, exclude_charter_id=None):
     - Case-insensitive uniqueness check against BOTH:
       a. Club.name (all active/chartered clubs), AND
       b. ClubCharterRequest.proposedClubName WHERE status IN ('PENDING', 'REVISION_REQUESTED').
     - Return True if unique, False if duplicate.
  2. submit(founder_id, proposed_name, category, mission, constitution_doc_url, advisor_name, advisor_email):
     - Validate category in ('ENGINEERING', 'SCIENCE', 'ARTS', 'COMMUNITY').
     - Validate non-empty mission, valid URL (http/https) for constitutionDocUrl, and valid university
       faculty advisorEmail (strictly @zewailcity.edu.eg per UC-18 Special Requirements).
     - Inside write_transaction(), enforce checkNameAvailable(); if duplicate, raise ConflictError (409).
     - Insert row with status='PENDING' and submittedAt=datetime('now').
  3. getByFounder(founder_id), listAll(status=None), getById(charter_id):
     - Join Student (founder fullName, email, major) for admin review display.
  4. resubmit(charter_id, founder_id, updates):
     - Allowed ONLY when founder owns the charter AND status == 'REVISION_REQUESTED'.
     - Re-validate fields & name uniqueness, update packet, reset status='PENDING'.
  5. approve(charter_id, admin_id, admin_user_id, ip_address=None):  [Used by FR-19 AdminController]
     - CRITICAL ATOMIC TRANSACTION (SDD Figure 4.8 & NFR-4):
       Inside ONE write_transaction() (BEGIN IMMEDIATE):
       a. Verify charter exists and status == 'PENDING'.
       b. Re-verify proposedClubName is not already in Club table.
       c. INSERT new Club record (recruitmentStatus='CLOSED' by default per FR-19, mission, category,
          facultyAdvisorName=advisorName, contactEmail=advisorEmail).
       d. INSERT Membership for founder_id in new club with status='ACTIVE',
          officerRoleTitle='President', committeeAssigned='Executive Board', joinDate=datetime('now').
       e. UPDATE ClubCharterRequest SET status='APPROVED', admin_id=? WHERE charterID=?.
       f. Record immutable AuditLog ('CHARTER_APPROVED', f'Club:{new_club_id}', ...).
       g. On ANY error -> full ROLLBACK (zero partial Club without President!).
  6. requestRevision(charter_id, admin_id, admin_user_id, feedback, ip_address=None):
     - Require non-empty feedbackNotes; set status='REVISION_REQUESTED', admin_id=?, feedbackNotes=?.
     - Record AuditLog ('CHARTER_REVISION_REQUESTED', ...).
  7. reject(charter_id, admin_id, admin_user_id, feedback, ip_address=None):
     - Require non-empty feedbackNotes; set status='REJECTED', admin_id=?, feedbackNotes=?.
     - Record AuditLog ('CHARTER_REJECTED', ...).
=========================================================================
"""
