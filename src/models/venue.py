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