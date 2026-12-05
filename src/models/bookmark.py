from datetime import datetime, timezone
from src.db import get_db_connection, write_transaction
from src.models.event import EventNotFoundError

class Bookmark:
    def __init__(
        self,
        bookmarkID=None,
        student_id=None,
        event_id=None,
        reminderSent=0,
        createdAt=None
    ):
        self.bookmarkID = bookmarkID
        self.student_id = student_id
        self.event_id = event_id
        self.reminderSent = reminderSent
        self.createdAt = createdAt

    @staticmethod
    def toggle(student_id, event_id):
        """Toggle a student's bookmark on an approved event."""
        with write_transaction() as conn:
            event = conn.execute(
                """
                SELECT eventID, approvalStatus
                FROM Event
                WHERE eventID = ?
                """,
                (event_id,)
            ).fetchone()
            if event is None or event["approvalStatus"] != "APPROVED":
                raise EventNotFoundError("Event not found")

            existing = conn.execute(
                """
                SELECT bookmarkID
                FROM Bookmark
                WHERE student_id = ?
                  AND event_id = ?
                """,
                (student_id, event_id)
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM Bookmark WHERE bookmarkID = ?",
                    (existing["bookmarkID"],)
                )
                return {"bookmarked": False}

            created_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """
                INSERT INTO Bookmark (student_id, event_id, reminderSent, createdAt)
                VALUES (?, ?, 0, ?)
                """,
                (student_id, event_id, created_at)
            )
            return {"bookmarked": True}

    @staticmethod
    def isBookmarked(student_id, event_id):
        """Return True if the student currently bookmarks the given event."""
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT 1
                FROM Bookmark
                WHERE student_id = ?
                  AND event_id = ?
                LIMIT 1
                """,
                (student_id, event_id)
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def listByStudent(student_id):
        """List all events bookmarked by a student in chronological order."""
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT
                    e.*,
                    v.buildingName,
                    v.roomNumber,
                    COALESCE(c.name, 'University Administration') AS hostName,
                    b.reminderSent,
                    b.createdAt AS bookmarkedAt
                FROM Bookmark b
                JOIN Event e ON e.eventID = b.event_id
                JOIN Venue v ON v.venueID = e.venue_id
                LEFT JOIN Club c ON c.clubID = e.club_id
                WHERE b.student_id = ?
                ORDER BY e.eventDate, e.startTime
                """,
                (student_id,)
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    @staticmethod
    def getPendingReminderTargets(event_id):
        """Return distinct emails of bookmarkers who have not yet received a 24h reminder."""
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT DISTINCT u.email
                FROM Bookmark b
                JOIN Student s ON s.studentID = b.student_id
                JOIN User u ON u.userID = s.userID
                WHERE b.event_id = ?
                  AND b.reminderSent = 0
                ORDER BY u.email
                """,
                (event_id,)
            ).fetchall()
            return [row["email"] for row in rows]
        finally:
            conn.close()

    @staticmethod
    def markReminderSent(event_id):
        """Mark all bookmarks for an event as having received the 24h reminder."""
        with write_transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE Bookmark
                SET reminderSent = 1
                WHERE event_id = ?
                  AND reminderSent = 0
                """,
                (event_id,)
            )
            return cursor.rowcount

    @staticmethod
    def markReminderSentForRecipient(event_id, email):
        with write_transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE Bookmark
                SET reminderSent = 1
                WHERE event_id = ?
                  AND reminderSent = 0
                  AND student_id IN (
                      SELECT s.studentID
                      FROM Student s
                      JOIN User u ON u.userID = s.userID
                      WHERE LOWER(u.email) = LOWER(?)
                  )
                """,
                (event_id, email)
            )
            return cursor.rowcount