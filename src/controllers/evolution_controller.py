"""
=========================================================================
[B2-03] BONUS 2 (+1.0 Grade): Controller EvolutionController (SRS v2.0 FR-21..25)
- FR-25 (Omar Ashraf): Strategy-Powered Personalized Event Recommendations implemented.
- FR-21 & FR-23 (Abdelrahman) and FR-22 & FR-24 (Ahmad): Placeholder slots preserved below.
=========================================================================
"""

from flask import Blueprint, jsonify, request, session

from src.controllers.auth_controller import require_student
from src.models.event import Event
from src.models.student import Student
from src.patterns.strategies import EventRecommender

evolution_bp = Blueprint("evolution", __name__, url_prefix="/api")


# =========================================================================
# FR-25 (Omar Ashraf): Strategy-Powered Personalized Event Recommendations
# =========================================================================


@evolution_bp.get("/events/recommendations")
@require_student
def get_event_recommendations():
    """Rank upcoming approved events using the requested recommendation strategy."""
    strategy_name = (request.args.get("strategy") or "major").strip().lower()
    try:
        recommender = EventRecommender.from_name(strategy_name)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    raw_limit = request.args.get("limit", "6")
    try:
        limit = max(1, min(int(raw_limit), 20))
    except (TypeError, ValueError):
        return jsonify({"error": "limit must be a valid integer."}), 400

    student_id = session.get("studentID")
    student = Student.getByStudentId(student_id)
    if student is None:
        return jsonify({"error": "Active student profile not found."}), 404

    dashboard = Student.getDashboardData(student_id)
    memberships = dashboard.get("club_memberships", [])
    events = Event.listEvents()

    recommendations = recommender.recommend(
        student=student.to_dict(),
        events=events,
        memberships=memberships,
        limit=limit,
    )

    return jsonify(
        {
            "strategy": recommender.strategy.name,
            "availableStrategies": list(EventRecommender.STRATEGY_MAP.keys()),
            "recommendations": recommendations,
            "count": len(recommendations),
        }
    ), 200


# =========================================================================
# [B2-03] Teammate Slots on evolution_bp:
# - FR-21 (Abdelrahman): POST/DELETE/GET /events/<int:event_id>/waitlist
# - FR-22 (Ahmad):       POST/GET /events/<int:event_id>/feedback
# - FR-23 (Abdelrahman): PUT /clubs/<int:club_id>/proposals/<int:proposal_id>
# - FR-24 (Ahmad):       GET/PATCH /clubs/<int:club_id>/budget/analytics|threshold
# =========================================================================
