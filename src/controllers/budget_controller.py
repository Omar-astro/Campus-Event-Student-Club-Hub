# BudgetController Flask Blueprint (FR-13 / FR-15 — Club Budget Ledger)
# Placeholder: P5-12

from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_club_officer
from src.models.budget_entry import BudgetEntry
from src.models.club import Club

budget_bp = Blueprint("budget", __name__, url_prefix="/api/clubs")


@budget_bp.route("/<int:club_id>/budget", methods=["GET"])
@require_club_officer
def get_club_budget(club_id):
    entries = BudgetEntry.listByClub(club_id)
    summary = BudgetEntry.getBalance(club_id)
    return jsonify({"entries": entries, "summary": summary}), 200


@budget_bp.route("/<int:club_id>/budget", methods=["POST"])
@require_club_officer
def add_budget_entry(club_id):
    data = request.get_json(silent=True) or {}
    try:
        result = BudgetEntry.add(
            club_id=club_id,
            treasurer_id=session.get("studentID"),
            entry_type=data.get("entryType"),
            amount=data.get("amount"),
            allocation=data.get("allocation") or data.get("description"),
            note=data.get("note"),
            entry_date=data.get("entryDate"),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify(result), 201


@budget_bp.route("/<int:club_id>/budget/<int:entry_id>", methods=["DELETE"])
@require_club_officer
def delete_budget_entry(club_id, entry_id):
    try:
        result = BudgetEntry.delete(entry_id, club_id)
    except LookupError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify(result), 200


@budget_bp.route("/<int:club_id>/budget/balance", methods=["GET"])
@require_club_officer
def get_club_budget_balance(club_id):
    summary = Club.getBudgetBalance(club_id)
    return jsonify({"summary": summary}), 200
