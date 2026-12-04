# ============================================================================
# Zewail Pulse — Bookmark Domain Model Template (FR-08)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: Bookmark)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-47] Event Bookmark Toggle & Reminder Deduplication Flag
# What needs to be built here:
# - Define class Bookmark with attributes: bookmarkID, student_id, event_id, reminderSent, createdAt.
# - toggle(student_id, event_id): if bookmark exists, delete row and return bookmarked=False;
#   otherwise insert new row (reminderSent=0, createdAt=UTC now) and return bookmarked=True.
# - listByStudent(student_id): return bookmarked Event records for student dashboard.
# - getPendingReminderTargets(event_id): return student emails where bookmark.event_id == event_id and reminderSent == 0.
# - markReminderSent(event_id): update reminderSent = 1 for event_id after 24h reminder dispatch to prevent duplicates.


from datetime import datetime, timezone
from event_db import transaction, rows, row
from typing import Any, Dict, List

from src.db import get_db_connection, write_transaction
from src.models.event import EventNotFoundError

class Bookmark:
    def _init_(self, bookmarkID, student_id, reminderSent, createAt):
        self.bookmarkID = bookmarkID
        self.student_id = student_id
        self.event_id = event_id
        self.reminderSent = reminderSent
        self.createAt = createAt

    @staticmethod
    def toggle(student_id, event_id):
        with transaction() as conn:
            row = conn.execute(
                "SELECT eventID FROM Event WHERE eventID = ?",
                (event_id,)
            ).fetchone()
            if not event:
                raise ValueError("Event not found")
            
            existing = conn.execute(
                """Select bookmarkID FROM Bookmark
                   WHERE student_id = ? AND event_id = ?"""
                (student_id, event_id)
            ).fetchone()
            if existing:
                conn.execute(
                    "DELETE FROM Bookmark WHERE bookmarkID = ?",
                    (existing["bookmarkID"],)
                )
                return {"bookmark": False}
            created_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                """INSERT INTO Bookmark
                   (student_id, event_id, reminderSent, createAt)
                   VALUES (?, ?, 0, ?)""",
                (student_id, event_id, created_at)
            )
            return {"bookmarked": True}

    @staticmethod
    def listByStudent(student_id):
        return rows(
            """SELECT e.*, v.buildingName, v.roomNumber,
                      COALESCE(c.name, 'University Administration') AS hostName
                FROM Bookmark b
                JOIN Event e ON e.eventID = b.event_id
                JOIN Venue v ON v.venueID = e.venue_id
                LEFT JOIN Club c ON c.clubID = e.club_id
                WHERE b.student_id = ?
                ORDER BY e.eventDate, e.startTime""",
            (student_id,)
        )
        
    @staticmethod
    def getPendingReminderTargets(event_id):
        return rows(
            """SELECT DISTINCT u.email
               FROM Bookmark b
               JOIN Student s ON s.studentID = b.student_id
               JOIN User u ON u.userID = s.userID
               WHERE b.event_id = ?
               AND b.reminderSent = 0"""
            (event_id,)
        )

    @staticmethod
    def markReminderSent(event_id):
        with write_transaction() as conn:
            conn.execute(
                """UPDATE Bookmark
                   SET reminderSent = 1
                   WHERE event_id = ?"""
                (event_id,),
            )
