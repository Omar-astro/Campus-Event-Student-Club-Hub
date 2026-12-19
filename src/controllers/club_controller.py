import os
import time
from flask import Blueprint, current_app, jsonify, request, session
from src.controllers.auth_controller import require_club_officer
from src.models.club import Club, VALID_CATEGORIES
from src.models.membership import Membership

club_bp = Blueprint("clubs", __name__, url_prefix="/api/clubs")

@club_bp.route("", methods=["GET"])
def list_clubs():
    raw_category = (request.args.get("category") or "").strip().upper()
    if raw_category and raw_category not in VALID_CATEGORIES:
        return jsonify({"error": f"Invalid category '{raw_category}'."}), 400

    search_query = request.args.get("q") or request.args.get("search") or ""
    clubs = Club.listClubs(category=raw_category or None, search=search_query or None)

    student_id = session.get("studentID")
    if student_id:
        for club in clubs:
            membership = Membership.getStudentClubMembership(student_id, club["clubID"])
            club["myMembershipStatus"] = membership["status"] if membership else None
            club["myOfficerRole"] = membership["officerRoleTitle"] if membership else None

    return jsonify({"clubs": clubs, "count": len(clubs)}), 200


@club_bp.route("/<int:club_id>", methods=["GET"])

def get_club_showcase(club_id:int):
    club = Club.getById(club_id)
    if club is None:
        return jsonify({"error": "Club is NOT found.."}), 404

    student_id = session.get("studentID")
    if student_id:
        membership = Membership.getStudentClubMembership(student_id, club_id)
        club["myMembership"] = membership
        if membership and membership["status"] == "ACTIVE":
            club["activeMembers"] = Club.getActiveMembers(club_id)
    else:
        club["myMembership"] = None

    return jsonify({"club": club}), 200


@club_bp.route("/<int:club_id>/showcase", methods=["PUT"])
@require_club_officer
def update_club_showcase(club_id: int):
    data = request.get_json(silent=True) or {}
    try:
        updated = Club.updateShowcase(
            club_id=club_id,
            mission=data.get("mission"),
            vision=data.get("vision"),
            meeting_schedule=data.get("meetingSchedule"),
            contact_email=data.get("contactEmail"),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Club mission & vision updated.", "club": updated}), 200


@club_bp.route("/<int:club_id>/banner", methods=["POST"])
@require_club_officer
def upload_club_banner(club_id: int):
    file_obj = request.files.get("banner")
    try:
        ext = Club.validateBanner(file_obj)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    upload_root = current_app.config.get("UPLOAD_FOLDER", "uploads")
    banners_dir = os.path.join(upload_root, "banners")
    os.makedirs(banners_dir, exist_ok=True)

    filename = f"club_{club_id}_{int(time.time())}.{ext}"
    file_obj.save(os.path.join(banners_dir, filename))

    banner_url = f"/uploads/banners/{filename}"
    try:
        updated = Club.updateBanner(club_id, banner_url)
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({
        "message": "Banner uploaded.",
        "bannerImage": banner_url,
        "club": updated,
    }), 200


@club_bp.route("/<int:club_id>/recruitment", methods=["PATCH"])
@require_club_officer
def toggle_club_recruitment(club_id: int):
    data = request.get_json(silent=True) or {}
    try:
        updated = Club.setRecruitment(club_id, data.get("recruitmentStatus"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({
        "message": f"Recruitment status set to {updated['recruitmentStatus']}.",
        "club": updated,
    }), 200

# =========================================================================
# [P5-13] Phase 5 Club Branding & Recruitment Endpoints (FR-15)
# Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
# What needs to be added here:
# 1. PUT /api/clubs/<int:club_id>/showcase  [@require_club_officer]
#    - Body: {mission, vision, meetingSchedule, contactEmail}
#    - Calls Club.updateShowcase(); returns 200 with updated club showcase.
# 2. POST /api/clubs/<int:club_id>/banner   [@require_club_officer]
#    - Multipart form-data file (`banner`); validates < 2MB JPG/PNG via Pillow (Club.validateBanner),
#      saves to /uploads/banners/, calls Club.updateBanner(); returns 200 with bannerImage URL.
# 3. PATCH /api/clubs/<int:club_id>/recruitment  [@require_club_officer]
#    - Body: {recruitmentStatus: 'OPEN' | 'BY_APPLICATION' | 'CLOSED'}
#    - Calls Club.setRecruitment(); returns 200 (public showcase immediately updates Join CTA).
# =========================================================================
