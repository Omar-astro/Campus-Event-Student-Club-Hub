from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_student
from src.models.club_charter_request import CharterError, ClubCharterRequest

charter_bp = Blueprint("charters", __name__, url_prefix="/api/charters")


@charter_bp.get("/check-name")
def check_club_name():
    """Live uniqueness check against active clubs and pending/revision charters (FR-18)."""
    proposed_name = (request.args.get("name") or "").strip()
    if not proposed_name:
        return jsonify({"name": "", "available": False, "error": "name query parameter is required."}), 400

    exclude_id = request.args.get("exclude_charter_id")
    exclude_int = None
    if exclude_id:
        try:
            exclude_int = int(exclude_id)
        except ValueError:
            return jsonify({"error": "exclude_charter_id must be an integer."}), 400

    available = ClubCharterRequest.checkNameAvailable(proposed_name, exclude_charter_id=exclude_int)
    return jsonify({"name": proposed_name, "available": available}), 200


@charter_bp.post("")
@require_student
def submit_charter():
    """Submit a new club charter application packet (FR-18)."""
    data = request.get_json(silent=True) or {}
    founder_id = session.get("studentID")

    try:
        charter = ClubCharterRequest.submit(
            founder_id=founder_id,
            proposed_name=data.get("proposedClubName"),
            category=data.get("category"),
            mission=data.get("mission"),
            constitution_doc_url=data.get("constitutionDocUrl"),
            advisor_name=data.get("advisorName"),
            advisor_email=data.get("advisorEmail"),
        )
    except CharterError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    return jsonify({
        "message": "Club charter application submitted for administrative review.",
        "charter": charter,
    }), 201


@charter_bp.get("/mine")
@require_student
def list_my_charters():
    """List charter applications submitted by the authenticated student (FR-18)."""
    founder_id = session.get("studentID")
    charters = ClubCharterRequest.getByFounder(founder_id)
    return jsonify({"charters": charters}), 200


@charter_bp.put("/<int:charter_id>")
@require_student
def resubmit_charter(charter_id):
    """Allow founder to edit and resubmit a REVISION_REQUESTED charter packet (FR-18)."""
    founder_id = session.get("studentID")
    data = request.get_json(silent=True) or {}

    try:
        charter = ClubCharterRequest.resubmit(charter_id, founder_id, data)
    except CharterError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    return jsonify({
        "message": "Charter application updated and resubmitted for review.",
        "charter": charter,
    }), 200