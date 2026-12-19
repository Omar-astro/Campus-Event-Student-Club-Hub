
from flask import Blueprint, jsonify, request, session

from src.controllers.auth_controller import require_student
from src.db import DatabaseError
from src.models.club_charter_request import CharterNotFoundError, ClubCharterRequest
from src.models.event_proposal import ConflictError

charter_bp = Blueprint("charters", __name__, url_prefix="/api/charters")


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _pick(data, *keys):
    for key in keys:
        if key in data:
            return data[key]
    return None


@charter_bp.get("/check-name")
def check_name():
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Query parameter 'name' is required."}), 400
    if len(name) > 80:
        return jsonify({"error": "Club name must be at most 80 characters."}), 400
    try:
        available = ClubCharterRequest.checkNameAvailable(name)
        return jsonify({"name": name, "available": available}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to check the club name."}), 500


@charter_bp.post("")
@require_student
def submit_charter():
    data = _json_body()
    try:
        charter = ClubCharterRequest.submit(
            founder_id=session["studentID"],
            proposed_name=_pick(data, "proposedClubName", "proposed_name"),
            category=data.get("category"),
            mission=data.get("mission"),
            constitution_doc_url=_pick(data, "constitutionDocUrl", "constitution_doc_url"),
            advisor_name=_pick(data, "advisorName", "advisor_name"),
            advisor_email=_pick(data, "advisorEmail", "advisor_email"),
        )
        return jsonify({"charter": charter}), 201
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to submit the charter application."}), 500


@charter_bp.get("/mine")
@require_student
def my_charters():
    try:
        return jsonify({"charters": ClubCharterRequest.getByFounder(session["studentID"])}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to load your charter applications."}), 500


@charter_bp.put("/<int:charter_id>")
@require_student
def resubmit_charter(charter_id):
    data = _json_body()
    try:
        charter = ClubCharterRequest.resubmit(
            charter_id=charter_id,
            founder_id=session["studentID"],
            proposed_name=_pick(data, "proposedClubName", "proposed_name"),
            category=data.get("category"),
            mission=data.get("mission"),
            constitution_doc_url=_pick(data, "constitutionDocUrl", "constitution_doc_url"),
            advisor_name=_pick(data, "advisorName", "advisor_name"),
            advisor_email=_pick(data, "advisorEmail", "advisor_email"),
        )
        return jsonify({"charter": charter}), 200
    except CharterNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to resubmit the charter application."}), 500