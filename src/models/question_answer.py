"""
=========================================================================
[P5-09] Model: QuestionAnswer (FR-14 — Club Q&A Forum & FR-20 Moderation)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS FR-14, UC-14, FR-20, UC-22 & SDD Section 4.2.2 / 4.4.3):
- Table: QuestionAnswer (qaID, club_id, student_id, officer_id, questionText, answerText,
  askedDate, answeredDate, isResolved, isHidden)
- Class: QuestionAnswer
  Methods to implement:
  1. ask(club_id, student_id, question_text):
     - Validate non-empty questionText (<= 1000 chars).
     - Insert row with askedDate=datetime('now'), isResolved=0, isHidden=0.
     - Return serialized Q&A thread dict.
  2. answer(qa_id, club_id, officer_id, answer_text):
     - Validate non-empty answerText and verify thread belongs to club_id and is not hidden.
     - Inside write_transaction(), record officer_id, answerText, answeredDate=datetime('now').
     - Handle concurrent officer reply cleanly (UC-14 Ext 4a: detect if already answered or update).
  3. resolve(qa_id, club_id, is_resolved=True):
     - Require thread to already have an authoritative answerText before setting isResolved=1.
     - Support reopening (isResolved=0) if a student posts a follow-up inquiry (UC-14 Sub-UC Ext 2a).
  4. hide(qa_id, admin_user_id, rationale, ip_address=None):
     - Used by FR-20 Admin Content Moderation (UC-22).
     - Inside write_transaction(), set isHidden=1 and record an immutable AuditLog entry
       (actionType='POST_HIDDEN', targetEntity=f'QuestionAnswer:{qa_id}', details=rationale, ipAddress).
  5. listByClub(club_id, include_hidden=False, resolved_filter=None):
     - Public views MUST filter WHERE isHidden = 0.
     - Join Student (asker) and Student+Membership (officer respondent + officerRoleTitle badge).
     - Support filtering active (isResolved=0) vs archived (isResolved=1) threads.
  6. listAllForModeration(include_hidden=True, club_id=None):
     - Used by Admin Governance Console (FR-20) to inspect and moderate public forum posts.
=========================================================================
"""
