from src.patterns.strategies import get_venue_slot_strategy
from src.repositories.event_repository import VenueRepository

_venues = VenueRepository()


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
        return Venue._from_row(_venues.get_by_id(venue_id))

    @staticmethod
    def listAll():
        return [Venue._from_row(row) for row in _venues.list_all()]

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
    
    OPEN_TIME = "08:00"
    CLOSE_TIME = "21:00"

    @staticmethod
    def _to_minutes(value):
        """Convert 'HH:MM' (or 'HH:MM:SS') to minutes since midnight."""
        try:
            parts = str(value).split(":")
            hours, minutes = int(parts[0]), int(parts[1])
        except (ValueError, IndexError):
            raise ValueError("Time must be in HH:MM format")
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            raise ValueError("Time must be in HH:MM format")
        return hours * 60 + minutes

    @staticmethod
    def _to_hhmm(total_minutes):
        return f"{total_minutes // 60:02d}:{total_minutes % 60:02d}"

    @staticmethod
    def isAvailable(
        venue_id,
        requested_date,
        start_time,
        end_time,
        exclude_proposal_id=None,
        conn=None,
    ):
        """
        Check whether a venue is free for [start_time, end_time) on a date,
        against APPROVED events and PENDING proposals (provisional holds).

        Returns (is_available: bool, conflicts: list[dict]).
        """
        start_min = Venue._to_minutes(start_time)
        end_min = Venue._to_minutes(end_time)
        if end_min <= start_min:
            raise ValueError("End time must be after start time")
        conflicts = _venues.find_overlapping_bookings(
            venue_id, requested_date, Venue._to_hhmm(start_min), Venue._to_hhmm(end_min),
            exclude_proposal_id=exclude_proposal_id, conn=conn,
        )
        return (len(conflicts) == 0, conflicts)

    @staticmethod
    def _busy_slots(conn, venue_id, date, exclude_proposal_id=None):
        """[(start_min, end_min)] taken by APPROVED events and PENDING proposals on a date."""
        return [
            (Venue._to_minutes(r["startTime"]), Venue._to_minutes(r["endTime"]))
            for r in _venues.list_bookings_on(
                venue_id, date, conn=conn, exclude_proposal_id=exclude_proposal_id)
        ]

    @staticmethod
    def suggestOpenSlots(
        venue_id,
        requested_date,
        duration_minutes=120,
        conn=None,
        max_suggestions=5,
        strategy=None,
        requested_start=None,
        exclude_proposal_id=None,
    ):
        """
        Suggest alternative slots using a pluggable VenueSlotStrategy (B1D-03),
        given as an instance or a name. `requested_start` ("HH:MM") anchors
        strategies such as SameTimeNextDaysStrategy.
        """
        if (
            not isinstance(duration_minutes, int)
            or isinstance(duration_minutes, bool)
            or duration_minutes <= 0
        ):
            raise ValueError("Duration must be a positive integer")

        if strategy is None or isinstance(strategy, str):
            strategy = get_venue_slot_strategy(strategy)
        start_min = Venue._to_minutes(requested_start) if requested_start else None

        return strategy.suggest(
            venue_id,
            requested_date,
            duration_minutes,
            Venue._busy_slots(conn, venue_id, requested_date, exclude_proposal_id),
            requested_start=start_min,
            busy_provider=lambda vid, day: Venue._busy_slots(conn, vid, day, exclude_proposal_id),
            max_suggestions=max_suggestions,
            open_min=Venue._to_minutes(Venue.OPEN_TIME),
            close_min=Venue._to_minutes(Venue.CLOSE_TIME),
        )