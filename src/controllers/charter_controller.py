"""
=========================================================================
[P5-22] Controller: CharterController (FR-18 — Club Charter Applications)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS FR-18, UC-18 & SDD Table 4.1 / Fig 4.2):
- Blueprint: charter_bp = Blueprint("charters", __name__, url_prefix="/api/charters")
- Endpoints to implement:
  1. GET /api/charters/check-name?name=<proposedName>
     - Live uniqueness check calling ClubCharterRequest.checkNameAvailable(name).
     - Returns 200 OK: {name, available: bool}.
  2. POST /api/charters  [@require_student]
     - Body: {proposedClubName, category, mission, constitutionDocUrl, advisorName, advisorEmail}
     - Calls ClubCharterRequest.submit(student_id, ...).
     - Duplicate club name against active clubs or pending charters -> 409 Conflict.
     - Invalid category / advisorEmail / constitution URL -> 400 Bad Request.
     - Success -> 201 Created with status='PENDING'.
  3. GET /api/charters/mine  [@require_student]
     - Calls ClubCharterRequest.getByFounder(student_id); returns founder's charter packets,
       statuses (PENDING, APPROVED, REVISION_REQUESTED, REJECTED), and admin feedbackNotes.
  4. PUT /api/charters/<int:charter_id>  [@require_student]
     - Allows founder to resubmit a charter currently in status='REVISION_REQUESTED'
       via ClubCharterRequest.resubmit(); resets status to 'PENDING'.
=========================================================================
"""
