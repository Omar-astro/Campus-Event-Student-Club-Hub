"""
=========================================================================
[P5-11] Controller: ContentController (FR-13 Announcements & FR-14 Q&A)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS FR-13, FR-14 & SDD Table 4.1 / Fig 4.2):
- Blueprint: content_bp = Blueprint("content", __name__, url_prefix="/api")
- Endpoints to implement:
  1. GET /api/clubs/<int:club_id>/announcements
     - Public (Visitor/Student/Officer); returns pinned-first list via Announcement.listByClub().
  2. POST /api/clubs/<int:club_id>/announcements  [@require_club_officer]
     - Body: {title, content, isPinned}
     - Calls Announcement.publish(); triggers optional member notification via EmailService.
     - Returns 201 Created with new announcement dict.
  3. PATCH /api/clubs/<int:club_id>/announcements/<int:announcement_id>/pin  [@require_club_officer]
     - Body: {isPinned: bool}
     - Calls Announcement.pin(); returns 200 OK.
  4. DELETE /api/clubs/<int:club_id>/announcements/<int:announcement_id>  [@require_club_officer]
     - Calls Announcement.delete(); returns 200 OK.
  5. GET /api/clubs/<int:club_id>/qa
     - Public (excludes hidden posts: include_hidden=False).
     - Optional query param ?resolved=true|false to toggle active vs archived Q&A tabs.
  6. POST /api/clubs/<int:club_id>/qa  [@require_student]
     - Body: {questionText}
     - Calls QuestionAnswer.ask(); returns 201 Created.
  7. POST /api/clubs/<int:club_id>/qa/<int:qa_id>/answer  [@require_club_officer]
     - Body: {answerText}
     - Calls QuestionAnswer.answer(); returns 200 OK with officer title badge metadata.
  8. PATCH /api/clubs/<int:club_id>/qa/<int:qa_id>/resolve  [@require_club_officer]
     - Body: {isResolved: true|false}
     - Calls QuestionAnswer.resolve(); returns 200 OK.

Notes:
- Zero raw SQL in controller; validate inputs and map ValueError->400, LookupError->404,
  PermissionError->403, ConflictError->409.
=========================================================================
"""
