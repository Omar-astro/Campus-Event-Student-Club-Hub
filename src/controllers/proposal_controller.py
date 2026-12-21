from flask import Blueprint, jsonify, request
from src.controllers.auth_controller import require_club_officer, require_student
from src.db import DatabaseError
from src.models.event_proposal import (
    ConflictError,
    EventProposal,
    ProposalNotFoundError,
    VenueConflictError,
)
from src.models.venue import Venue

proposal_bp = Blueprint("proposals", __name__, url_prefix="/api")


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _pick(data, *keys):
    """Return the first present key (supports camelCase and snake_case payloads)."""
    for key in keys:
        if key in data:
            return data[key]
    return None


def _conflict_response(exc):
    return jsonify({
        "error": str(exc),
        "conflicts": exc.conflicts,
        "suggestedSlots": exc.suggested_slots,
    }), 409


@proposal_bp.get("/venues")
def list_venues():
    try:
        return jsonify({"venues": [v.to_dict() for v in Venue.listAll()]}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to load venues."}), 500


@proposal_bp.post("/proposals/check-conflict")
@require_student
def check_conflict():
    data = _json_body()
    venue_id = _pick(data, "venue_id", "venueID", "venueId")
    date = _pick(data, "requestedDate", "requested_date")
    start = _pick(data, "startTime", "start_time")
    end = _pick(data, "endTime", "end_time")
    attendance = _pick(data, "expectedAttendance", "expected_attendance")

    try:
        if venue_id is None or not date or not start or not end:
            raise ValueError("venue_id, requestedDate, startTime and endTime are required")
        if attendance is not None:
            Venue.checkCapacity(venue_id, attendance)
        available, conflicts = Venue.isAvailable(venue_id, date, start, end)
        slots = []
        if not available:
            duration = Venue._to_minutes(end) - Venue._to_minutes(start)
            slots = Venue.suggestOpenSlots(venue_id, date, duration_minutes=duration)
        return jsonify({
            "available": available,
            "conflicts": conflicts,
            "suggestedSlots": slots,
        }), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to check venue availability."}), 500


@proposal_bp.post("/clubs/<int:club_id>/proposals")
@require_club_officer
def submit_proposal(club_id):
    data = _json_body()
    try:
        proposal = EventProposal.submit(
            club_id=club_id,
            venue_id=_pick(data, "venue_id", "venueID", "venueId"),
            title=data.get("title"),
            description=data.get("description"),
            category=data.get("category"),
            requested_date=_pick(data, "requestedDate", "requested_date"),
            start_time=_pick(data, "startTime", "start_time"),
            end_time=_pick(data, "endTime", "end_time"),
            expected_attendance=_pick(data, "expectedAttendance", "expected_attendance"),
        )
        return jsonify({"proposal": proposal}), 201
    except VenueConflictError as exc:
        return _conflict_response(exc)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to submit the proposal."}), 500


@proposal_bp.get("/clubs/<int:club_id>/proposals")
@require_club_officer
def list_club_proposals(club_id):
    try:
        return jsonify({"proposals": EventProposal.listByClub(club_id)}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to load proposals."}), 500


@proposal_bp.delete("/clubs/<int:club_id>/proposals/<int:proposal_id>")
@require_club_officer
def withdraw_proposal(club_id, proposal_id):
    try:
        proposal = EventProposal.withdraw(proposal_id, club_id)
        return jsonify({"proposal": proposal}), 200
    except ProposalNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except DatabaseError:
        return jsonify({"error": "Unable to withdraw the proposal."}), 500


# [B2-03 / FR-23] Optional BONUS 2 Slot (branch bonus/req-evolution — Abdelrahman):
# 1. Accept optional excludeProposalId in POST /api/proposals/check-conflict and pass to Venue.isAvailable().
# 2. Add PUT /api/clubs/<int:club_id>/proposals/<int:proposal_id> [@require_club_officer]
#    delegating to EventProposal.update_or_resubmit(...) and returning 200 {"proposal": ...}.

from flask import Blueprint, jsonify, request

from src.controllers.auth_controller import require_club_officer, require_student
from src.db import DatabaseError
from src.models.event_proposal import (
    ConflictError,
    EventProposal,
    ProposalNotFoundError,
    VenueConflictError,
)
from src.models.venue import Venue
from src.patterns.strategies import get_venue_slot_strategy

proposal_bp = Blueprint("proposals", __name__, url_prefix="/api")


def _json_body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _pick(data, *keys):
    """Return the first present key (supports camelCase and snake_case payloads)."""
    for key in keys:
        if key in data:
            return data[key]
    return None


def _conflict_response(exc):
    return jsonify({
        "error": str(exc),
        "conflicts": exc.conflicts,
        "suggestedSlots": exc.suggested_slots,
    }), 409


@proposal_bp.get("/venues")
def list_venues():
    try:
        return jsonify({"venues": [v.to_dict() for v in Venue.listAll()]}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to load venues."}), 500


@proposal_bp.post("/proposals/check-conflict")
@require_student
def check_conflict():
    data = _json_body()
    venue_id = _pick(data, "venue_id", "venueID", "venueId")
    date = _pick(data, "requestedDate", "requested_date")
    start = _pick(data, "startTime", "start_time")
    end = _pick(data, "endTime", "end_time")
    attendance = _pick(data, "expectedAttendance", "expected_attendance")

    try:
        if venue_id is None or not date or not start or not end:
            raise ValueError("venue_id, requestedDate, startTime and endTime are required")
        if attendance is not None:
            Venue.checkCapacity(venue_id, attendance)
        strategy = get_venue_slot_strategy(_pick(data, "suggestionStrategy", "suggestion_strategy"))
        exclude_id = _pick(data, "excludeProposalId", "exclude_proposal_id")
        available, conflicts = Venue.isAvailable(
            venue_id, date, start, end,
            exclude_proposal_id=exclude_id if isinstance(exclude_id, int) else None,
        )
        slots = []
        if not available:
            duration = Venue._to_minutes(end) - Venue._to_minutes(start)
            slots = Venue.suggestOpenSlots(
                venue_id, date, duration_minutes=duration,
                strategy=strategy, requested_start=start,
                exclude_proposal_id=exclude_id if isinstance(exclude_id, int) else None,
            )
        return jsonify({
            "available": available,
            "conflicts": conflicts,
            "suggestedSlots": slots,
        }), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to check venue availability."}), 500


@proposal_bp.post("/clubs/<int:club_id>/proposals")
@require_club_officer
def submit_proposal(club_id):
    data = _json_body()
    try:
        proposal = EventProposal.submit(
            club_id=club_id,
            venue_id=_pick(data, "venue_id", "venueID", "venueId"),
            title=data.get("title"),
            description=data.get("description"),
            category=data.get("category"),
            requested_date=_pick(data, "requestedDate", "requested_date"),
            start_time=_pick(data, "startTime", "start_time"),
            end_time=_pick(data, "endTime", "end_time"),
            expected_attendance=_pick(data, "expectedAttendance", "expected_attendance"),
            suggestion_strategy=_pick(data, "suggestionStrategy", "suggestion_strategy"),
        )
        return jsonify({"proposal": proposal}), 201
    except VenueConflictError as exc:
        return _conflict_response(exc)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to submit the proposal."}), 500


@proposal_bp.get("/clubs/<int:club_id>/proposals")
@require_club_officer
def list_club_proposals(club_id):
    try:
        proposals = EventProposal.listByClub(club_id)
        counts = EventProposal.revisionCounts(club_id)
        for p in proposals:
            p["revisionCount"] = counts.get(p["proposalID"], 0)
        return jsonify({"proposals": proposals}), 200
    except DatabaseError:
        return jsonify({"error": "Unable to load proposals."}), 500


@proposal_bp.delete("/clubs/<int:club_id>/proposals/<int:proposal_id>")
@require_club_officer
def withdraw_proposal(club_id, proposal_id):
    try:
        proposal = EventProposal.withdraw(proposal_id, club_id)
        return jsonify({"proposal": proposal}), 200
    except ProposalNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except DatabaseError:
        return jsonify({"error": "Unable to withdraw the proposal."}), 500


_EDIT_KEYS = {
    "venue_id": ("venue_id", "venueID", "venueId"),
    "title": ("title",),
    "description": ("description",),
    "category": ("category",),
    "requestedDate": ("requestedDate", "requested_date"),
    "startTime": ("startTime", "start_time"),
    "endTime": ("endTime", "end_time"),
    "expectedAttendance": ("expectedAttendance", "expected_attendance"),
}


@proposal_bp.put("/clubs/<int:club_id>/proposals/<int:proposal_id>")
@require_club_officer
def edit_and_resubmit_proposal(club_id, proposal_id):
    """FR-23: edit a PENDING/REJECTED/WITHDRAWN proposal and put it back in the review queue."""
    data = _json_body()
    changes = {}
    for field, aliases in _EDIT_KEYS.items():
        for alias in aliases:
            if alias in data:
                changes[field] = data[alias]
                break
    try:
        proposal = EventProposal.editAndResubmit(
            proposal_id, club_id, changes,
            suggestion_strategy=_pick(data, "suggestionStrategy", "suggestion_strategy"),
        )
        return jsonify({"proposal": proposal}), 200
    except ProposalNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except VenueConflictError as exc:
        return _conflict_response(exc)
    except ConflictError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError:
        return jsonify({"error": "Unable to update the proposal."}), 500


@proposal_bp.get("/clubs/<int:club_id>/proposals/<int:proposal_id>/revisions")
@require_club_officer
def proposal_revisions(club_id, proposal_id):
    try:
        return jsonify({"revisions": EventProposal.listRevisions(proposal_id, club_id)}), 200
    except ProposalNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseError:
        return jsonify({"error": "Unable to load the revision history."}), 500