import json
from datetime import datetime, timezone
from src.models.audit_log import AuditLog
from src.models.event import Event
from src.models.venue import Venue
from src.patterns.strategies import get_venue_slot_strategy

VALID_STATUSES = {"PENDING", "APPROVED", "REJECTED", "WITHDRAWN"}
from src.repositories.event_repository import EventProposalRepository

_proposals = EventProposalRepository()


class VenueConflictError(Exception):
    """Venue/time slot is already taken (HTTP 409). Carries conflicts + suggested slots."""

    status_code = 409

    def __init__(self, conflicts, suggested_slots):
        super().__init__("Venue is not available for the requested time slot")
        self.conflicts = conflicts
        self.suggested_slots = suggested_slots


class ConflictError(Exception):
    """Proposal was already decided/withdrawn (HTTP 409)."""

    status_code = 409


class ProposalNotFoundError(LookupError):
    """Proposal does not exist (HTTP 404)."""

    status_code = 404


class EventProposal:


    @staticmethod
    def _clean_text(value, field, max_len=None, required=True):
        if value is None or not isinstance(value, str):
            if required:
                raise ValueError(f"{field} is required")
            return None
        value = value.strip()
        if not value:
            if required:
                raise ValueError(f"{field} is required")
            return None
        if max_len and len(value) > max_len:
            raise ValueError(f"{field} must be at most {max_len} characters")
        return value

    @staticmethod
    def _validate_date(value):
        try:
            return datetime.strptime(str(value), "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise ValueError("requested_date must be in YYYY-MM-DD format")


    @staticmethod
    def _require_pending(row):
        if row is None:
            raise ProposalNotFoundError("Proposal not found")
        if row["status"] != "PENDING":
            raise ConflictError("Proposal has already been decided")

    @staticmethod
    def getById(proposal_id):
        return _proposals.get_by_id(proposal_id)

    @staticmethod
    def listByClub(club_id):
        return _proposals.list_by_club(club_id)

    @staticmethod
    def listPending(status=None):
        """List proposals filtered by status (default 'PENDING'), oldest first."""
        status = (status or "PENDING").upper()
        if status not in VALID_STATUSES:
            raise ValueError("Invalid proposal status")
        return _proposals.list_by_status(status)

    @staticmethod
    def _validate_fields(venue_id, title, description, category, requested_date,
                         start_time, end_time, expected_attendance, suggestion_strategy):
        """Shared by submit() and editAndResubmit(); returns the cleaned values."""
        get_venue_slot_strategy(suggestion_strategy)  
        title = EventProposal._clean_text(title, "title", 120)
        description = EventProposal._clean_text(description, "description", required=False)
        category = EventProposal._clean_text(category, "category", 40, required=False)
        requested_date = EventProposal._validate_date(requested_date)

        start_min = Venue._to_minutes(start_time)
        end_min = Venue._to_minutes(end_time)
        if start_min >= end_min:
            raise ValueError("Start time must be before end time")
        start_time = Venue._to_hhmm(start_min)
        end_time = Venue._to_hhmm(end_min)

        if (
            not isinstance(expected_attendance, int)
            or isinstance(expected_attendance, bool)
            or expected_attendance <= 0
        ):
            raise ValueError("Expected attendance must be a positive integer")

        Venue.checkCapacity(venue_id, expected_attendance)
        return title, description, category, requested_date, start_time, end_time

    @staticmethod
    def editAndResubmit(proposal_id, club_id, changes, suggestion_strategy=None):
        """FR-23: edit a PENDING, REJECTED or WITHDRAWN proposal in place and re-queue it."""
        with _proposals.transaction() as conn:
            old = _proposals.get_by_id(proposal_id, conn=conn)
            if old is None or old["club_id"] != club_id:
                raise ProposalNotFoundError("Proposal not found")
            if old["status"] == "APPROVED":
                raise ConflictError("An approved proposal can no longer be edited")

            data = {**old, **changes}
            venue_id = data["venue_id"]
            attendance = data["expectedAttendance"]
            (title, description, category, date,
             start, end) = EventProposal._validate_fields(
                venue_id, data["title"], data["description"], data["category"],
                data["requestedDate"], data["startTime"], data["endTime"],
                attendance, suggestion_strategy)

            available, conflicts = Venue.isAvailable(
                venue_id, date, start, end, exclude_proposal_id=proposal_id, conn=conn)
            if not available:
                slots = Venue.suggestOpenSlots(
                    venue_id, date,
                    duration_minutes=Venue._to_minutes(end) - Venue._to_minutes(start),
                    conn=conn, strategy=suggestion_strategy, requested_start=start,
                    exclude_proposal_id=proposal_id)
                raise VenueConflictError(conflicts, slots)

            _proposals.add_revision(
                proposal_id, old["status"], json.dumps(old), old["adminFeedback"], conn)
            _proposals.resubmit(
                proposal_id,
                (venue_id, title, description, category, date, start, end, attendance),
                conn)
        return EventProposal.getById(proposal_id)

    @staticmethod
    def listRevisions(proposal_id, club_id):
        proposal = _proposals.get_by_id(proposal_id)
        if proposal is None or proposal["club_id"] != club_id:
            raise ProposalNotFoundError("Proposal not found")
        revisions = _proposals.list_revisions(proposal_id)
        for revision in revisions:
            revision["previousSnapshot"] = json.loads(revision["previousSnapshot"])
        return revisions

    @staticmethod
    def revisionCounts(club_id):
        return _proposals.count_revisions_by_club(club_id)

    @staticmethod
    def submit(
        club_id,
        venue_id,
        title,
        description,
        category,
        requested_date,
        start_time,
        end_time,
        expected_attendance,
        suggestion_strategy=None,
    ):
        (title, description, category, requested_date,
         start_time, end_time) = EventProposal._validate_fields(
            venue_id, title, description, category, requested_date,
            start_time, end_time, expected_attendance, suggestion_strategy)
        start_min, end_min = Venue._to_minutes(start_time), Venue._to_minutes(end_time)

        def check(conn):
            if not _proposals.club_exists(club_id, conn=conn):
                raise ValueError("Club not found")
            available, conflicts = Venue.isAvailable(
                venue_id, requested_date, start_time, end_time, conn=conn
            )
            if not available:
                slots = Venue.suggestOpenSlots(
                    venue_id,
                    requested_date,
                    duration_minutes=end_min - start_min,
                    conn=conn,
                    strategy=suggestion_strategy,
                    requested_start=start_time,
                )
                raise VenueConflictError(conflicts, slots)

        proposal_id = _proposals.insert_with_hold(
            (club_id, venue_id, title, description, category, requested_date,
             start_time, end_time, expected_attendance),
            check,
        )
        return EventProposal.getById(proposal_id)

    @staticmethod
    def withdraw(proposal_id, club_id):
        """Withdraw a PENDING proposal, releasing the provisional venue hold."""
        def check(row):
            if row is None or row["club_id"] != club_id:
                raise ProposalNotFoundError("Proposal not found")
            if row["status"] != "PENDING":
                raise ConflictError("Proposal has already been reviewed or withdrawn")

        _proposals.withdraw(proposal_id, check)
        return EventProposal.getById(proposal_id)

    @staticmethod
    def approve(proposal_id, admin_id, admin_user_id, ip_address=None):
        """FR-17: approve a PENDING proposal and create the Event atomically."""
        def check(conn, proposal):
            EventProposal._require_pending(proposal)
            venue = Venue.getById(proposal["venue_id"])
            if venue is None or proposal["expectedAttendance"] > venue.seatingCapacity:
                raise ValueError("Requested capacity exceeds venue seating capacity")
            _, conflicts = Venue.isAvailable(
                proposal["venue_id"],
                proposal["requestedDate"],
                proposal["startTime"],
                proposal["endTime"],
                exclude_proposal_id=proposal_id,
                conn=conn,
            )
            event_conflicts = [c for c in conflicts if c["type"] == "EVENT"]
            if event_conflicts:
                raise VenueConflictError(event_conflicts, [])

        def audit(conn, proposal, event_id):
            AuditLog.record(
                admin_user_id,
                "PROPOSAL_APPROVED",
                f"EventProposal:{proposal_id}",
                details=f"Approved '{proposal['title']}' (event {event_id})",
                ip_address=ip_address,
                conn=conn,
            )

        event_id = _proposals.approve_and_commit_event(
            proposal_id, admin_id, check, Event.createFromProposal, audit)
        return {
            "proposal": EventProposal.getById(proposal_id),
            "event": Event.getById(event_id),
        }

    @staticmethod
    def reject(proposal_id, admin_id, admin_user_id, feedback, ip_address=None):
        """FR-17: reject a PENDING proposal (feedback mandatory), releasing the hold."""
        feedback = EventProposal._clean_text(feedback, "feedback")

        def audit(conn):
            AuditLog.record(
                admin_user_id,
                "PROPOSAL_REJECTED",
                f"EventProposal:{proposal_id}",
                details=feedback,
                ip_address=ip_address,
                conn=conn,
            )

        _proposals.reject_with_feedback(
            proposal_id, admin_id, feedback, EventProposal._require_pending, audit)
        return EventProposal.getById(proposal_id)