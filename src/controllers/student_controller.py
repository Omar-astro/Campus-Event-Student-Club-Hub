# ============================================================================
# Zewail Pulse — StudentController Flask Blueprint Template (FR-03, FR-04)
# Reference: SDD Table 4.1, Figure 4.2 & SRS FR-03 / FR-04
# Note: Code removed — placeholder comments only.
# ============================================================================

import os
import uuid
from flask import Blueprint, current_app, jsonify, request, session

from src.controllers.auth_controller import require_student
from src.models.student import Student, StudentDomainError
from src.models.user import User

student_bp = Blueprint("students", __name__, url_prefix="/api/students")


def _apply_session_badge_filter(dashboard_data):
    cleared = session.get("cleared_badges") or {}
    cleared_ann = set(cleared.get("announcements") or [])
    cleared_qa = set(cleared.get("qa") or [])

    ann_block = dashboard_data.get("unread_announcements") or {"count": 0, "items": []}
    if cleared.get("all_announcements"):
        ann_items = []
    else:
        ann_items = [
            item for item in ann_block.get("items", [])
            if item.get("announcementID") not in cleared_ann and item.get("clubID") not in cleared_ann
        ]
    dashboard_data["unread_announcements"] = {
        "count": len(ann_items),
        "items": ann_items,
    }

    qa_block = dashboard_data.get("answered_qa_badges") or {"count": 0, "items": []}
    if cleared.get("all_qa"):
        qa_items = []
    else:
        qa_items = [
            item for item in qa_block.get("items", [])
            if item.get("qaID") not in cleared_qa and item.get("eventID") not in cleared_qa
        ]
    dashboard_data["answered_qa_badges"] = {
        "count": len(qa_items),
        "items": qa_items,
    }

    dashboard_data["total_unread_badges"] = len(ann_items) + len(qa_items)
    return dashboard_data


# [PH-26] Profile Retrieval, Metadata Update & Avatar Upload (FR-03)
# What needs to be built here:
# - GET /api/students/me (@require_student): return current Student profile + User email.
# - PUT /api/students/me (@require_student): validate phoneNumber, major, cohortYear (2020-2030),
#   and bio (<= 500 chars); call Student.updateProfile(...) and return updated profile (200 OK / 400 Bad Request).
# - POST /api/students/me/avatar (@require_student): accept multipart/form-data image file,
#   call Student.validateAvatar() (strictly JPEG/PNG MIME & magic-byte check, < 2MB per Scenario 3.2),
#   save sanitized file under UPLOAD_FOLDER/avatars/, call Student.updateProfilePicture(), and return 200 with new URL.
@student_bp.get("/me")
@require_student
def get_my_profile():
    student = Student.getByStudentId(session["studentID"])
    user = User.findById(session["userID"])
    if student is None or user is None:
        return jsonify({"error": "Student profile not found."}), 404

    return jsonify({
        "student": student.to_dict(),
        "email": user.email,
    }), 200


@student_bp.put("/me")
@require_student
def update_my_profile():
    data = request.get_json(silent=True) or {}
    try:
        updated = Student.updateProfile(
            session["studentID"],
            phone_number=data.get("phoneNumber"),
            major=data.get("major"),
            cohort_year=data.get("cohortYear"),
            bio=data.get("bio"),
        )
    except StudentDomainError as exc:
        return jsonify({"error": str(exc)}), 400

    if updated is None:
        return jsonify({"error": "Student profile not found."}), 404

    return jsonify({
        "message": "Profile updated successfully.",
        "student": updated.to_dict(),
    }), 200


@student_bp.post("/me/avatar")
@require_student
def upload_my_avatar():
    file = request.files.get("avatar") or request.files.get("file")
    if file is None:
        return jsonify({"error": "No avatar file provided."}), 400

    try:
        meta = Student.validateAvatar(file.stream, file.filename)
    except StudentDomainError as exc:
        return jsonify({"error": str(exc)}), 400

    avatars_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "avatars")
    os.makedirs(avatars_dir, exist_ok=True)

    filename = f"{session['studentID']}_{uuid.uuid4().hex[:8]}_{meta['sanitized_filename']}"
    dest_path = os.path.join(avatars_dir, filename)
    file.stream.seek(0)
    file.save(dest_path)

    relative_path = f"/uploads/avatars/{filename}"
    updated = Student.updateProfilePicture(session["studentID"], relative_path)
    return jsonify({
        "message": "Profile picture updated.",
        "profilePicture": relative_path,
        "student": updated.to_dict() if updated else None,
    }), 200


# [PH-27] Centralized Dashboard Feed & Unread Badge Clearance (FR-04)
# What needs to be built here:
# - GET /api/students/me/dashboard (@require_student): call Student.getDashboardData(studentID)
#   returning upcoming registered events + digital tickets, bookmarked events, active/pending club memberships,
#   executive officer roles, unread announcement/Q&A badges, and recommendations when empty (< 2.0s per NFR-1).
# - POST /api/students/me/badges/clear (@require_student): mark inspected club announcement or Q&A badge
#   as viewed/cleared for the session/user and return updated unread badge count (Scenario 4.2).
@student_bp.get("/me/dashboard")
@require_student
def get_my_dashboard():
    dashboard_data = Student.getDashboardData(session["studentID"])
    _apply_session_badge_filter(dashboard_data)
    return jsonify(dashboard_data), 200


@student_bp.post("/me/badges/clear")
@require_student
def clear_my_badges():
    payload = request.get_json(silent=True) or {}
    badge_type = (payload.get("type") or "all").strip().lower()
    raw_ids = payload.get("ids")
    if raw_ids is None and payload.get("id") is not None:
        raw_ids = [payload.get("id")]

    cleared = dict(session.get("cleared_badges") or {})
    if badge_type in ("announcements", "announcement", "all"):
        if raw_ids is None:
            cleared["all_announcements"] = True
        else:
            existing = set(cleared.get("announcements") or [])
            existing.update(raw_ids)
            cleared["announcements"] = list(existing)

    if badge_type in ("qa", "q&a", "all"):
        if raw_ids is None:
            cleared["all_qa"] = True
        else:
            existing = set(cleared.get("qa") or [])
            existing.update(raw_ids)
            cleared["qa"] = list(existing)

    session["cleared_badges"] = cleared
    session.modified = True

    dashboard_data = _apply_session_badge_filter(Student.getDashboardData(session["studentID"]))
    return jsonify({
        "message": "Unread badges cleared.",
        "unread_announcements_count": dashboard_data["unread_announcements"]["count"],
        "answered_qa_count": dashboard_data["answered_qa_badges"]["count"],
        "total_unread_badges": dashboard_data["total_unread_badges"],
    }), 200
