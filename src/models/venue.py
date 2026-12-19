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

    # [P5-18] Venue Conflict Engine (FR-16 & NFR-5)
    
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
        Check whether a venue is free for [start_time, end_time) on a date.

        Overlap rule: existing.startTime < end_time AND existing.endTime > start_time,
        checked against APPROVED events and PENDING proposals (provisional holds).

        If `conn` is passed (e.g. inside EventProposal.submit() BEGIN IMMEDIATE),
        it is used as-is and NOT closed. Otherwise a connection is opened/closed here.

        Returns (is_available: bool, conflicts: list[dict]).
        """
        start_min = Venue._to_minutes(start_time)
        end_min = Venue._to_minutes(end_time)
        if end_min <= start_min:
            raise ValueError("End time must be after start time")

        start_time = Venue._to_hhmm(start_min)
        end_time = Venue._to_hhmm(end_min)

        owns_conn = conn is None
        if owns_conn:
            conn = get_db_connection()
        try:
            conflicts = []

            event_rows = conn.execute(
                """
                SELECT eventID, title, startTime, endTime
                FROM Event
                WHERE venue_id = ?
                  AND eventDate = ?
                  AND approvalStatus = 'APPROVED'
                  AND startTime < ?
                  AND endTime > ?
                ORDER BY startTime
                """,
                (venue_id, requested_date, end_time, start_time),
            ).fetchall()
            for row in event_rows:
                conflicts.append({
                    "type": "EVENT",
                    "id": row["eventID"],
                    "title": row["title"],
                    "startTime": row["startTime"],
                    "endTime": row["endTime"],
                })

            proposal_sql = """
                SELECT proposalID, title, startTime, endTime
                FROM EventProposal
                WHERE venue_id = ?
                  AND requestedDate = ?
                  AND status = 'PENDING'
                  AND startTime < ?
                  AND endTime > ?
            """
            params = [venue_id, requested_date, end_time, start_time]
            if exclude_proposal_id is not None:
                proposal_sql += " AND proposalID != ?"
                params.append(exclude_proposal_id)
            proposal_sql += " ORDER BY startTime"

            for row in conn.execute(proposal_sql, params).fetchall():
                conflicts.append({
                    "type": "PROPOSAL",
                    "id": row["proposalID"],
                    "title": row["title"],
                    "startTime": row["startTime"],
                    "endTime": row["endTime"],
                })

            return (len(conflicts) == 0, conflicts)
        finally:
            if owns_conn:
                conn.close()

    @staticmethod
    def suggestOpenSlots(
        venue_id,
        requested_date,
        duration_minutes=120,
        conn=None,
        max_suggestions=5,
    ):
        """
        Scan the campus operating window (08:00-21:00) and return up to
        `max_suggestions` non-overlapping free slots of `duration_minutes`
        as [{"startTime": "HH:MM", "endTime": "HH:MM"}, ...].
        """
        if (
            not isinstance(duration_minutes, int)
            or isinstance(duration_minutes, bool)
            or duration_minutes <= 0
        ):
            raise ValueError("Duration must be a positive integer")

        open_min = Venue._to_minutes(Venue.OPEN_TIME)
        close_min = Venue._to_minutes(Venue.CLOSE_TIME)

        owns_conn = conn is None
        if owns_conn:
            conn = get_db_connection()
        try:
            busy = []
            rows = conn.execute(
                """
                SELECT startTime, endTime FROM Event
                WHERE venue_id = ? AND eventDate = ? AND approvalStatus = 'APPROVED'
                UNION ALL
                SELECT startTime, endTime FROM EventProposal
                WHERE venue_id = ? AND requestedDate = ? AND status = 'PENDING'
                """,
                (venue_id, requested_date, venue_id, requested_date),
            ).fetchall()
            for row in rows:
                busy.append((
                    Venue._to_minutes(row["startTime"]),
                    Venue._to_minutes(row["endTime"]),
                ))
            busy.sort()

            suggestions = []
            cursor = open_min
            step = 30  
            while (
                cursor + duration_minutes <= close_min
                and len(suggestions) < max_suggestions
            ):
                slot_end = cursor + duration_minutes
                clash_end = None
                for b_start, b_end in busy:
                    if b_start < slot_end and b_end > cursor:
                        clash_end = b_end if clash_end is None else max(clash_end, b_end)
                if clash_end is None:
                    suggestions.append({
                        "startTime": Venue._to_hhmm(cursor),
                        "endTime": Venue._to_hhmm(slot_end),
                    })
                    cursor = slot_end  
                else:
                    cursor = max(cursor + step, ((clash_end + step - 1) // step) * step)
            return suggestions
        finally:
            if owns_conn:
                conn.close()