# ContentController Flask Blueprint (FR-13 Announcements; FR-14 Q&A to be added next)
# Placeholder: P5-11

from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_club_officer, require_student
from src.models.announcement import Announcement
from src.models.membership import Membership
from src.models.question_answer import QuestionAnswer

content_bp = Blueprint("content", __name__, url_prefix="/api")


# ----------------------------------------------------------------------------
# FR-13: Club Announcements & Pinning (Enrolled ACTIVE members only)
# ----------------------------------------------------------------------------
@content_bp.route("/clubs/<int:club_id>/announcements", methods=["GET"])
@require_student
def list_announcements(club_id):
    student_id = session.get("studentID")
    membership = Membership.getStudentClubMembership(student_id, club_id)
    if not membership or membership.get("status") != "ACTIVE":
        return jsonify({"error": "Only enrolled club members can view announcements."}), 403

    announcements = Announcement.listByClub(club_id)
    return jsonify({"announcements": announcements, "count": len(announcements)}), 200


@content_bp.route("/clubs/<int:club_id>/announcements", methods=["POST"])
@require_club_officer
def publish_announcement(club_id):
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    content = data.get("content")
    is_pinned = bool(data.get("isPinned", False))

    try:
        item = Announcement.publish(
            club_id=club_id,
            author_id=session.get("studentID"),
            title=title,
            content=content,
            is_pinned=is_pinned,
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Announcement published.", "announcement": item}), 201


@content_bp.route("/clubs/<int:club_id>/announcements/<int:announcement_id>/pin", methods=["PATCH"])
@require_club_officer
def toggle_pin_announcement(club_id, announcement_id):
    data = request.get_json(silent=True) or {}
    is_pinned = bool(data.get("isPinned", True))

    try:
        item = Announcement.pin(announcement_id, club_id, is_pinned=is_pinned)
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Pin status updated.", "announcement": item}), 200


@content_bp.route("/clubs/<int:club_id>/announcements/<int:announcement_id>", methods=["DELETE"])
@require_club_officer
def delete_announcement(club_id, announcement_id):
    try:
        Announcement.delete(announcement_id, club_id)
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Announcement deleted."}), 200

# ----------------------------------------------------------------------------
# FR-14: Club Q&A Forum (Enrolled ACTIVE members only)
# ----------------------------------------------------------------------------
@content_bp.route("/clubs/<int:club_id>/qa", methods=["GET"])
@require_student
def list_club_qa(club_id):
    student_id = session.get("studentID")
    membership = Membership.getStudentClubMembership(student_id, club_id)
    if not membership or membership.get("status") != "ACTIVE":
        return jsonify({"error": "Only enrolled club members can view the Q&A forum."}), 403

    resolved_param = request.args.get("resolved")
    resolved_filter = None
    if resolved_param is not None:
        val = resolved_param.strip().lower()
        if val in ("true", "1", "yes"):
            resolved_filter = True
        elif val in ("false", "0", "no"):
            resolved_filter = False

    threads = QuestionAnswer.listByClub(
        club_id=club_id,
        include_hidden=False,
        resolved_filter=resolved_filter,
    )
    return jsonify({"questions": threads, "count": len(threads)}), 200


@content_bp.route("/clubs/<int:club_id>/qa", methods=["POST"])
@require_student
def ask_question(club_id):
    student_id = session.get("studentID")
    membership = Membership.getStudentClubMembership(student_id, club_id)
    if not membership or membership.get("status") != "ACTIVE":
        return jsonify({"error": "Only enrolled club members can post questions."}), 403

    data = request.get_json(silent=True) or {}
    try:
        thread = QuestionAnswer.ask(club_id, student_id, data.get("questionText"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Question posted.", "question": thread}), 201


@content_bp.route("/clubs/<int:club_id>/qa/<int:qa_id>/answer", methods=["POST"])
@require_club_officer
def answer_question(club_id, qa_id):
    data = request.get_json(silent=True) or {}
    try:
        thread = QuestionAnswer.answer(qa_id, club_id, session.get("studentID"), data.get("answerText"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Answer posted.", "question": thread}), 200


@content_bp.route("/clubs/<int:club_id>/qa/<int:qa_id>/resolve", methods=["PATCH"])
@require_club_officer
def resolve_question(club_id, qa_id):
    data = request.get_json(silent=True) or {}
    is_resolved = bool(data.get("isResolved", True))
    try:
        thread = QuestionAnswer.resolve(qa_id, club_id, is_resolved=is_resolved)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Q&A status updated.", "question": thread}), 200
