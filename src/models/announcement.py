# Announcement Domain Model (FR-13)
# Placeholder: P5-07

from src.db import get_db_connection, write_transaction


class Announcement:
    # Publish a new club announcement (pinned or normal)
    @staticmethod
    def publish(club_id, author_id, title, content, is_pinned=False):
        clean_title = (title or "").strip()
        clean_content = (content or "").strip()

        if not clean_title or len(clean_title) > 120:
            raise ValueError("Title is required and must be 120 characters or less.")
        if not clean_content:
            raise ValueError("Announcement content is required.")

        pinned_val = 1 if is_pinned else 0

        with write_transaction() as conn:
            club = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if club is None:
                raise LookupError("Club not found.")

            cur = conn.execute(
                """
                INSERT INTO Announcement (club_id, author_id, title, content, publishDate, isPinned)
                VALUES (?, ?, ?, ?, datetime('now'), ?)
                """,
                (club_id, author_id, clean_title, clean_content, pinned_val),
            )
            new_id = cur.lastrowid

            row = conn.execute(
                """
                SELECT a.*, s.fullName AS authorName, m.officerRoleTitle
                FROM Announcement a
                JOIN Student s ON s.studentID = a.author_id
                LEFT JOIN Membership m
                  ON m.student_id = a.author_id AND m.club_id = a.club_id AND m.status = 'ACTIVE'
                WHERE a.announcementID = ?
                """,
                (new_id,),
            ).fetchone()
            return dict(row)

    # Pin or unpin an announcement
    @staticmethod
    def pin(announcement_id, club_id, is_pinned=True):
        pinned_val = 1 if is_pinned else 0
        with write_transaction() as conn:
            row = conn.execute(
                "SELECT announcementID FROM Announcement WHERE announcementID = ? AND club_id = ?",
                (announcement_id, club_id),
            ).fetchone()
            if row is None:
                raise LookupError("Announcement not found in this club.")

            conn.execute(
                "UPDATE Announcement SET isPinned = ? WHERE announcementID = ?",
                (pinned_val, announcement_id),
            )
            updated = conn.execute(
                "SELECT * FROM Announcement WHERE announcementID = ?",
                (announcement_id,),
            ).fetchone()
            return dict(updated)

    # List announcements for a club (pinned first, newest first)
    @staticmethod
    def listByClub(club_id, limit=50):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT a.*, s.fullName AS authorName, m.officerRoleTitle
                FROM Announcement a
                JOIN Student s ON s.studentID = a.author_id
                LEFT JOIN Membership m
                  ON m.student_id = a.author_id AND m.club_id = a.club_id AND m.status = 'ACTIVE'
                WHERE a.club_id = ?
                ORDER BY a.isPinned DESC, a.publishDate DESC, a.announcementID DESC
                LIMIT ?
                """,
                (club_id, limit),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # Delete an announcement
    @staticmethod
    def delete(announcement_id, club_id):
        with write_transaction() as conn:
            row = conn.execute(
                "SELECT announcementID FROM Announcement WHERE announcementID = ? AND club_id = ?",
                (announcement_id, club_id),
            ).fetchone()
            if row is None:
                raise LookupError("Announcement not found in this club.")

            conn.execute("DELETE FROM Announcement WHERE announcementID = ?", (announcement_id,))
            return {"deleted": True, "announcementID": announcement_id}
