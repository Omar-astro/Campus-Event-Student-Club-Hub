# ============================================================================
# Zewail Pulse — Event Domain Model Template (FR-05, FR-06, FR-08)
# Reference: SDD Figure 4.2, Figure 4.3 & Section 4.4.3 (Table: Event)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-43] Event Discovery Queries, Multi-Tag Filtering & Showcase Details (FR-05, FR-06)
# What needs to be built here:
# - Define class Event with attributes: eventID, club_id (nullable), venue_id, title, description,
#   category, majorFocus, eventDate, startTime, endTime, capacity, posterImage, approvalStatus.
# - listEvents(search=None, category=None, major=None, date_from=None, date_to=None, only_open=False):
#   query APPROVED events joined with Venue and Club (LEFT JOIN Club so club_id=NULL maps hostName to
#   "University Administration" per FR-06 Scenario 6.3), dynamically computing registeredCount and availableSeats.
# - getById(event_id): return full event metadata, venue seatingCapacity, host info, and derived capacity status.

# [PH-44] Derived Capacity Calculation & 24-Hour Reminder Target Query (FR-06, FR-08)
# What needs to be built here:
# - getAvailableCapacity(event_id, conn=None): compute Event.capacity - COUNT(EventRegistration WHERE status='REGISTERED').
#   Never store registeredCount in DB; always verify capacity <= Venue.seatingCapacity.
# - isFull(event_id, conn=None): return True when getAvailableCapacity(event_id) <= 0.
# - getEventsDueForReminder(window_start, window_end): select APPROVED events whose start timestamp falls
#   within the 24-hour reminder window so EventController.sendDueReminders() can notify attendees & bookmarkers.

from datetime import datetime
from src.db import get_db_connection
from event_db import row, rows

class EventNotFoundError(LookupError):
  pass

class Event:
    def __init__(
        self, eventID, club_id, venue_id, title, description,
        category, majorFocus, eventDate, startTime, endTime,
        capacity, posterImage, approvalStatus
    ):
        self.eventID = eventID
        self.club_id = club_id
        self.venue_id = venue_id
        self.title = title
        self.description = description
        self.category = category
        self.majorFocus = majorFocus
        self.eventDate = eventDate
        self.startTime = startTime
        self.endTime = endTime
        self.capacity = capacity
        self.posterImage = posterImage
        self.approvalStatus = approvalStatus

    @staticmethod
    def _base_query():
        return """
            SELECT
                e.*,
                v.buildingName,
                v.roomNumber,
                v.seatingCapacity,
                COALESCE(c.name, 'University Administration') AS hostName,

                (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                    AND r.status = 'REGISTERED'
                ) AS registeredCount,

                e.capacity - (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                    AND r.status = 'REGISTERED'
                ) AS availableSeats

            FROM Event e
            JOIN Venue v ON v.venueID = e.venue_id
            LEFT JOIN Club c ON c.clubID = e.club_id
        """

    @staticmethod
    def _validate_capacity(event):
        if event and event["capacity"] > event["seatingCapacity"]:
            raise ValueError(
                "Event capacity cannot exceed venue seating capacity"
            )

    @classmethod
    def listEvents(
        cls,
        search=None,
        category=None,
        major=None,
        date_from=None,
        date_to=None,
        only_open=False
    ):

        sql = cls._base_query() + " WHERE e.approvalStatus = 'APPROVED'"
        params = []

        if search and search.strip():
            term = f"%{search.strip()}%"

            sql += """
                AND (
                    e.title LIKE ?
                    OR e.description LIKE ?
                    OR COALESCE(c.name, 'University Administration') LIKE ?
                    OR v.buildingName LIKE ?
                )
            """

            params.extend([term, term, term, term])

        if category and category.strip():
            sql += " AND LOWER(e.category) = LOWER(?)"
            params.append(category.strip())

        if major and major.strip():
            sql += """
                AND (
                    LOWER(e.majorFocus) = (LOWER)?
                    OR e.majorFocus IN ('All','All Majors')
                    OR e.majorFocus IS NULL
                )
            """
            params.append(major.strip())

        if date_from:
            sql += " AND e.eventDate >= ?"
            params.append(date_from)

        if date_to:
            sql += " AND e.eventDate <= ?"
            params.append(date_to)

        if only_open:
            sql += """
                AND e.capacity - (
                    SELECT COUNT(*)
                    FROM EventRegistration r
                    WHERE r.event_id = e.eventID
                    AND r.status = 'REGISTERED'
                ) > 0
            """

        sql += " ORDER BY e.eventDate, e.startTime, e.eventID"
        events = rows(sql, tuple(params))
        for event in events:
            cls._validate_capacity(event)

        return events

    @classmethod
    def getById(cls, event_id):
        event = row(
            cls._base_query() + """
                WHERE e.eventID = ?
                AND e.approvalStatus IN ('APPROVED', 'CANCELLED')
            """,
            (event_id,)
        )
      
        cls._validate_capacity(event)
        return event

    @staticmethod
    def getAvailableCapacity(event_id, conn=None):
        owns_connection = conn is None
        if owns_connection:
            conn = get_connection()
        try:
            data = conn.execute(
                """
                SELECT
                    e.capacity,
                    v.seatingCapacity,
                    COUNT(
                        CASE WHEN r.status = 'REGISTERED' THEN 1 END
                    ) AS registeredCount
                FROM Event e
                JOIN Venue v ON v.venueID = e.venue_id
                LEFT JOIN EventRegistration r
                    ON r.event_id = e.eventID
                WHERE e.eventID = ?
                GROUP BY e.eventID, e.capacity, v.seatingCapacity
                """,
                (event_id,)
            ).fetchone()

            if not data or data["approvalStatus"] != "APPROVED":
                raise EventNotError("Event not found")

            if data["capacity"] > data["seatingCapacity"]:
                raise ValueError("Event capacity cannot exceed venue seating capacity")

            return int(data["capacity"] - data["registeredCount"])

        finally:
            if owns_connection:
                conn.close()

    @classmethod
    def isFull(cls, event_id, conn=None):
        return cls.getAvailableCapacity(event_id, conn) <= 0

    @staticmethod
    def getEventsDueForReminder(window_start, window_end):
        return rows(
            """
            SELECT
                e.*,
                v.buildingName,
                v.roomNumber,
                v.seatingCapacity,
                COALESCE(
                    c.name,
                    'University Administration'
                ) AS hostName

            FROM Event e

            JOIN Venue v ON v.venueID = e.venue_id

            LEFT JOIN Club c ON c.clubID = e.club_id

            WHERE e.approvalStatus = 'APPROVED'

            AND datetime(
                e.eventDate || ' ' || e.startTime
            )
            BETWEEN datetime(?) AND datetime(?)

            ORDER BY e.eventDate, e.startTime
            """,
            (window_start, window_end)
        )
