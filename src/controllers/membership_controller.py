from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_student
from src.models.membership import (
    ClubNotFoundError,
    DuplicateMembershipError,
    Membership,
    RecruitmentClosedError,
)

membership_bp = Blueprint("memberships", __name__)

@require_student

def apply_for_club(club_id):
    data = request.get_json(silent=True) or {}
    committee_pref = (data.get("committeePreference") or "").strip()
    statement = (data.get("statement") or "").strip()

    if not statement:
        return jsonify({"error": "Statement of interest is required."}), 400
    
    if len(committee_pref) > 50:
        return jsonify({"error": "Committee preference must be Maximum 50."}), 400    
    
    student_id = session.get("studentID")

    try:
        membership = Membership.apply(student_id, club_id, committee_pref, statement)
    except ClubNotFoundError as e:
        return jsonify({"error": str(e)}), 404           # Error 404 :)
    except RecruitmentClosedError as e:
        return jsonify({"error": str(e)}), 403
    except DuplicateMembershipError as e:
        return jsonify({"error": str(e)}), 409
    
    
    if membership["status"] == "ACTIVE":
        msg = "WEclome, you have been automatically accepted to join the club!( make sure to check out the events)"
    else:
        msg = "Application submitted, waiting for approval. (please be patient)"

    return jsonify({"message": msg, "membership": membership}), 201
