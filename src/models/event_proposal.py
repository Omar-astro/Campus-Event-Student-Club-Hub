from datetime import datetime, timezone
from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog
from src.models.event import Event
from src.models.venue import Venue

VALID_STATUSES = {"PENDING", "APPROVED", "REJECTED", "WITHDRAWN"}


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
    _SELECT = """
        SELECT p.proposalID, p.club_id, c.name AS clubName,
               p.venue_id, v.buildingName, v.roomNumber, v.seatingCapacity,
               p.admin_id, p.event_id, p.title, p.description, p.category,
               p.requestedDate, p.startTime, p.endTime, p.expectedAttendance,
               p.status, p.adminFeedback, p.submittedAt
        FROM EventProposal p
        JOIN Venue v ON v.venueID = p.venue_id
        JOIN Club c ON c.clubID = p.club_id
    """

    @staticmethod
    def _row_to_dict(row):
        return dict(row) if row is not None else None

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
    def _fetch(conn, proposal_id):
        return conn.execute(
            EventProposal._SELECT + " WHERE p.proposalID = ?", (proposal_id,)
        ).fetchone()

    @staticmethod
    def getById(proposal_id):
        conn = get_db_connection()
        try:
            return EventProposal._row_to_dict(EventProposal._fetch(conn, proposal_id))
        finally:
            conn.close()

    @staticmethod
    def listByClub(club_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                EventProposal._SELECT
                + " WHERE p.club_id = ? ORDER BY p.submittedAt DESC, p.proposalID DESC",
                (club_id,),
            ).fetchall()
            return [EventProposal._row_to_dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def listPending(status=None):
        """List proposals filtered by status (default 'PENDING'), oldest first."""
        status = (status or "PENDING").upper()
        if status not in VALID_STATUSES:
            raise ValueError("Invalid proposal status")
        conn = get_db_connection()
        try:
            rows = conn.execute(
                EventProposal._SELECT
                + " WHERE p.status = ? ORDER BY p.submittedAt, p.proposalID",
                (status,),
            ).fetchall()
            return [EventProposal._row_to_dict(r) for r in rows]
        finally:
            conn.close()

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
    ):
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

        with write_transaction() as conn:
            club = conn.execute(
                "SELECT clubID FROM Club WHERE clubID = ?", (club_id,)
            ).fetchone()
            if club is None:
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
                )
                raise VenueConflictError(conflicts, slots)

            cursor = conn.execute(
                """
                INSERT INTO EventProposal
                    (club_id, venue_id, title, description, category, requestedDate,
                     startTime, endTime, expectedAttendance, status, submittedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)
                """,
                (
                    club_id, venue_id, title, description, category, requested_date,
                    start_time, end_time, expected_attendance,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            proposal_id = cursor.lastrowid

        return EventProposal.getById(proposal_id)

    @staticmethod
    def withdraw(proposal_id, club_id):
        """Withdraw a PENDING proposal, releasing the provisional venue hold."""
        with write_transaction() as conn:
            row = EventProposal._fetch(conn, proposal_id)
            if row is None or row["club_id"] != club_id:
                raise ProposalNotFoundError("Proposal not found")
            if row["status"] != "PENDING":
                raise ConflictError("Proposal has already been reviewed or withdrawn")
            conn.execute(
                "UPDATE EventProposal SET status = 'WITHDRAWN' WHERE proposalID = ?",
                (proposal_id,),
            )
        return EventProposal.getById(proposal_id)

    # [B2-03 / FR-23] Optional BONUS 2 Slot (branch bonus/req-evolution — Abdelrahman):
    # Implement EventProposal.update_or_resubmit(proposal_id, club_id, venue_id, title,
    # description, category, requested_date, start_time, end_time, expected_attendance):
    #   - Only allow PENDING, REJECTED, or WITHDRAWN (raise ConflictError if APPROVED).
    #   - Validate fields + Venue.checkCapacity() + Venue.isAvailable(..., exclude_proposal_id=proposal_id).
    #   - Update columns, reset status = 'PENDING', clear admin_id = NULL & adminFeedback = NULL.

    @staticmethod
    def approve(proposal_id, admin_id, admin_user_id, ip_address=None):
        """FR-17: approve a PENDING proposal and create the Event atomically."""
        with write_transaction() as conn:
            row = EventProposal._fetch(conn, proposal_id)
            if row is None:
                raise ProposalNotFoundError("Proposal not found")
            if row["status"] != "PENDING":
                raise ConflictError("Proposal has already been decided")
            proposal = dict(row)

            capacity = conn.execute(
                "SELECT seatingCapacity FROM Venue WHERE venueID = ?",
                (proposal["venue_id"],),
            ).fetchone()
            if capacity is None or proposal["expectedAttendance"] > capacity["seatingCapacity"]:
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

            event_id = Event.createFromProposal(conn, proposal)

            conn.execute(
                """
                UPDATE EventProposal
                SET status = 'APPROVED', admin_id = ?, event_id = ?
                WHERE proposalID = ?
                """,
                (admin_id, event_id, proposal_id),
            )
            AuditLog.record(
                admin_user_id,
                "PROPOSAL_APPROVED",
                f"EventProposal:{proposal_id}",
                details=f"Approved '{proposal['title']}' (event {event_id})",
                ip_address=ip_address,
                conn=conn,
            )

        return {
            "proposal": EventProposal.getById(proposal_id),
            "event": Event.getById(event_id),
        }

    @staticmethod
    def reject(proposal_id, admin_id, admin_user_id, feedback, ip_address=None):
        """FR-17: reject a PENDING proposal (feedback mandatory), releasing the hold."""
        feedback = EventProposal._clean_text(feedback, "feedback")
        with write_transaction() as conn:
            row = EventProposal._fetch(conn, proposal_id)
            if row is None:
                raise ProposalNotFoundError("Proposal not found")
            if row["status"] != "PENDING":
                raise ConflictError("Proposal has already been decided")
            conn.execute(
                """
                UPDATE EventProposal
                SET status = 'REJECTED', admin_id = ?, adminFeedback = ?
                WHERE proposalID = ?
                """,
                (admin_id, feedback, proposal_id),
            )
            AuditLog.record(
                admin_user_id,
                "PROPOSAL_REJECTED",
                f"EventProposal:{proposal_id}",
                details=feedback,
                ip_address=ip_address,
                conn=conn,
            )
        return EventProposal.getById(proposal_id)