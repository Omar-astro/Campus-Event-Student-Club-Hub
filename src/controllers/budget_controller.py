# BudgetController Flask Blueprint (FR-13 — Itemized Club Budget Ledger)
# Placeholder: P5-12

from functools import wraps
from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_club_officer
from src.models.budget_entry import BudgetEntry
from src.models.club import Club
from src.models.membership import Membership

try:
    from src.controllers.auth_controller import require_club_treasurer
except ImportError:
    def require_club_treasurer(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            student_id = session.get("studentID")
            if not student_id:
                return jsonify({"error": "Authentication required."}), 401
            club_id = kwargs.get("club_id")
            membership = Membership.getStudentClubMembership(student_id, club_id)
            role = (membership or {}).get("officerRoleTitle") or ""
            if (membership or {}).get("status") != "ACTIVE" or role.strip().lower() not in ("treasurer", "president"):
                return jsonify({"error": "Club Treasurer privileges required."}), 403
            return fn(*args, **kwargs)
        return wrapper


budget_bp = Blueprint("budget", __name__, url_prefix="/api/clubs")


@budget_bp.route("/<int:club_id>/budget", methods=["GET"])
@require_club_officer
def get_club_budget(club_id):
    entries = BudgetEntry.listByClub(club_id)
    summary = BudgetEntry.getBalance(club_id)
    return jsonify({"entries": entries, "summary": summary}), 200


@budget_bp.route("/<int:club_id>/budget", methods=["POST"])
@require_club_treasurer
def add_budget_entry(club_id):
    data = request.get_json(silent=True) or {}
    try:
        result = BudgetEntry.add(
            club_id=club_id,
            treasurer_id=session.get("studentID"),
            entry_type=data.get("entryType"),
            amount=data.get("amount"),
            description=data.get("description"),
            entry_date=data.get("entryDate"),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify(result), 201


@budget_bp.route("/<int:club_id>/budget/balance", methods=["GET"])
@require_club_officer
def get_club_budget_balance(club_id):
    summary = Club.getBudgetBalance(club_id)
    return jsonify({"summary": summary}), 200
