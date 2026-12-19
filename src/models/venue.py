from src.db import get_db_connection

class Venue:
    def __init__(
        self,
        venueID,
        buildingName,
        roomNumber,
        seatingCapacity
    ):
        self.venueID = venueID
        self.buildingName = buildingName
        self.roomNumber = roomNumber
        self.seatingCapacity = seatingCapacity

    def to_dict(self):
        return {
            "venueID": self.venueID,
            "buildingName": self.buildingName,
            "roomNumber": self.roomNumber,
            "seatingCapacity": self.seatingCapacity,
        }

    @staticmethod
    def _from_row(row):
        if row is None:
            return None

        return Venue(
            venueID=row["venueID"],
            buildingName=row["buildingName"],
            roomNumber=row["roomNumber"],
            seatingCapacity=row["seatingCapacity"]
        )

    @staticmethod
    def getById(venue_id):
        conn = get_db_connection()
        try:
            venue = conn.execute(
                """
                SELECT venueID, buildingName,
                       roomNumber, seatingCapacity
                FROM Venue
                WHERE venueID = ?
                """,
                (venue_id,)
            ).fetchone()

            return Venue._from_row(venue)
        finally:
            conn.close()

    @staticmethod
    def listAll():
        conn = get_db_connection()
        try:
            venues = conn.execute(
                """
                SELECT venueID, buildingName,
                       roomNumber, seatingCapacity
                FROM Venue
                ORDER BY buildingName, roomNumber
                """
            ).fetchall()
            return [
                Venue._from_row(venue)
                for venue in venues
            ]

        finally:
            conn.close()

    @staticmethod
    def checkCapacity(venue_id, requested_capacity):
        if not isinstance(requested_capacity, int) or isinstance(requested_capacity, bool):
            raise ValueError("Capacity must be a positive integer")

        if requested_capacity <= 0:
            raise ValueError("Capacity must be greater than zero")

        venue = Venue.getById(venue_id)

        if venue is None:
            raise ValueError("Venue not found")

        if requested_capacity > venue.seatingCapacity:
            raise ValueError(
                "Requested capacity exceeds venue seating capacity"
            )
        return True

# =========================================================================
# [P5-18] Phase 5 Venue Conflict Engine Extensions (FR-16 & NFR-5)
# Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
# What needs to be added here (per SDD Fig 4.2 & Fig 4.6):
# 1. isAvailable(venue_id, requested_date, start_time, end_time, exclude_proposal_id=None, conn=None):
#    - Accept optional active transaction `conn` (used inside EventProposal.submit() BEGIN IMMEDIATE).
#    - Check interval overlap (existing.startTime < end_time AND existing.endTime > start_time) against:
#      a. Event WHERE venue_id = ? AND eventDate = ? AND approvalStatus = 'APPROVED'
#      b. EventProposal WHERE venue_id = ? AND requestedDate = ? AND status = 'PENDING'
#         (excluding exclude_proposal_id if provided).
#    - Return (is_available: bool, conflicts: list[dict]).
# 2. suggestOpenSlots(venue_id, requested_date, duration_minutes=120, conn=None):
#    - Scan campus operating window (e.g., 08:00–21:00) on requested_date and return up to 3–5
#      non-overlapping open {startTime, endTime} suggestions for the officer (Scenario 16.2).
#    - [B1D-03] On bonus/design-patterns, delegates to pluggable VenueSlotStrategy.
# =========================================================================
