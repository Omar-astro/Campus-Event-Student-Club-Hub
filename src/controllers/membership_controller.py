
from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_club_officer, require_student
from src.models.membership import Membership, MembershipError
from src.services.email_service import EmailService

membership_bp = Blueprint("memberships", __name__)
@membership_bp.route("/api/clubs/<int:club_id>/apply", methods=["POST"])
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
        membership = Membership.apply(session.get("studentID"), club_id, committee_pref, statement)
    except MembershipError as e:
        return jsonify({"error": str(e)}), e.status_code


    
    
    if membership["status"] == "ACTIVE":
        msg = "WEclome, you have been automatically accepted to join the club!( make sure to check out the events)"
    else:
        msg = "Application submitted, waiting for approval. (please be patient)"

    return jsonify({"message": msg, "membership": membership}), 201



# [PH-64] Officer Queue & Atomic Decision Review (FR-11, NFR-5)
@membership_bp.route("/api/clubs/<int:club_id>/applications", methods=["GET"])
@require_club_officer
def get_club_applications(club_id):
    apps = Membership.getPendingQueue(club_id)
    return jsonify({"applications": apps, "count": len(apps)}), 200



@membership_bp.route("/api/memberships/<int:membership_id>/decision", methods=["PATCH"])
@require_student
def review_membership_application(membership_id):
    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "").strip().upper()
    if decision not in ("APPROVE", "REJECT"):
        return jsonify({"error": "Decision must be APPROVE or REJECT."}), 400

    target = Membership.getById(membership_id)
    if target is None:
        return jsonify({"error": "Application not found."}), 404

    if not Membership.isOfficer(session.get("studentID"), target["club_id"]):
        return jsonify({"error": "Club officer privileges required."}), 403

    try:
        result = Membership.decide(
            membership_id,
            target["club_id"],
            decision,
            data.get("committeeAssigned"),
            data.get("reviewNote"),
        )
    except MembershipError as e:
        return jsonify({"error": str(e)}), e.status_code

    EmailService.send_membership_decision_email(
        result["applicantEmail"],
        result["clubName"],
        result["status"],
        result["reviewNote"],
    )
    return jsonify({"message": f"Application {result['status'].lower()}.", "membership": result}), 200

## depature

@membership_bp.route("/api/clubs/<int:club_id>/leave", methods=["POST"])
@require_student
def leave_club(club_id):
    try:
        result = Membership.leave(session.get("studentID"), club_id)
    except MembershipError as e:
        return jsonify({"error": str(e)}), e.status_code

    return jsonify({"message": "You have left the club.", "membership": result}), 200

## Offboarding (kicking off someone)

@membership_bp.route("/api/clubs/<int:club_id>/offboard/<string:target_student_id>", methods=["POST"])
@require_club_officer
def offboard_club_member(club_id, target_student_id):
    try:
        result = Membership.offboardMember(
            session.get("studentID"), club_id, target_student_id, request.remote_addr
        )
    except MembershipError as e:
        return jsonify({"error": str(e)}), e.status_code

    return jsonify({"message": "Member offboarded.", "membership": result}), 200

## hadnign the role over:

@membership_bp.route("/api/clubs/<int:club_id>/handover", methods=["POST"])
@require_club_officer
def handover_leadership(club_id):
    data = request.get_json(silent=True) or {}
    successor_id = (data.get("successorStudentID") or "").strip()
    role_title = (data.get("roleTitle") or "").strip()

    if not successor_id or not role_title:
        return jsonify({"error": "successorStudentID and roleTitle are required."}), 400

    try:
        result = Membership.transferRole(
            session.get("studentID"), club_id, successor_id, role_title, request.remote_addr
        )
    except MembershipError as e:
        return jsonify({"error": str(e)}), e.status_code

    return jsonify({"message": "Leadership role transferred.", "handover": result}), 200
