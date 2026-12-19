"""
[B1C-04] Club, Membership, Content & Charter Repositories
Owner: Ahmad Magdy (202400517)
Simple repository classes isolating SQLite queries for the club domain.
"""

from src.db import get_db_connection, write_transaction

try:
    from src.repositories.base_repository import BaseRepository
except ImportError:
    class BaseRepository:
        def fetch_one(self, sql, params=(), conn=None):
            if conn is not None:
                row = conn.execute(sql, params).fetchone()
                return dict(row) if row else None
            c = get_db_connection()
            try:
                row = c.execute(sql, params).fetchone()
                return dict(row) if row else None
            finally:
                c.close()

        def fetch_all(self, sql, params=(), conn=None):
            if conn is not None:
                rows = conn.execute(sql, params).fetchall()
                return [dict(r) for r in rows]
            c = get_db_connection()
            try:
                rows = c.execute(sql, params).fetchall()
                return [dict(r) for r in rows]
            finally:
                c.close()

        def execute(self, sql, params=(), conn=None):
            if conn is not None:
                cur = conn.execute(sql, params)
                return cur.lastrowid
            with write_transaction() as tx:
                cur = tx.execute(sql, params)
                return cur.lastrowid

        def transaction(self):
            return write_transaction()


class ClubRepository(BaseRepository):
    def list_clubs(self, category=None, search=None):
        sql = "SELECT * FROM Club WHERE 1=1"
        params = []
        if category:
            sql += " AND category = ?"
            params.append(category.upper())
        if search:
            term = f"%{search.strip()}%"
            sql += " AND (name LIKE ? OR mission LIKE ? OR category LIKE ?)"
            params.extend([term, term, term])
        sql += " ORDER BY name ASC"
        return self.fetch_all(sql, params)

    def get_by_id(self, club_id):
        return self.fetch_one("SELECT * FROM Club WHERE clubID = ?", (club_id,))

    def get_recruitment_status(self, club_id):
        row = self.fetch_one("SELECT recruitmentStatus FROM Club WHERE clubID = ?", (club_id,))
        return row["recruitmentStatus"] if row else None

    def update_showcase(self, club_id, mission, vision, schedule, email):
        with self.transaction() as conn:
            conn.execute(
                "UPDATE Club SET mission = ?, vision = ?, meetingSchedule = ?, contactEmail = ? WHERE clubID = ?",
                (mission, vision, schedule, email, club_id),
            )
        return self.get_by_id(club_id)

    def update_banner(self, club_id, banner_path):
        with self.transaction() as conn:
            conn.execute("UPDATE Club SET bannerImage = ? WHERE clubID = ?", (banner_path, club_id))
        return self.get_by_id(club_id)

    def set_recruitment(self, club_id, status):
        with self.transaction() as conn:
            conn.execute("UPDATE Club SET recruitmentStatus = ? WHERE clubID = ?", (status, club_id))
        return self.get_by_id(club_id)

    def get_officers(self, club_id):
        return self.fetch_all(
            """
            SELECT m.*, s.fullName, s.major, s.cohortYear
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            WHERE m.club_id = ? AND m.status = 'ACTIVE'
              AND m.officerRoleTitle IS NOT NULL AND TRIM(m.officerRoleTitle) != ''
            ORDER BY s.fullName ASC
            """,
            (club_id,),
        )

    def get_active_members(self, club_id):
        return self.fetch_all(
            """
            SELECT m.*, s.fullName, s.major, s.cohortYear
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            WHERE m.club_id = ? AND m.status = 'ACTIVE'
            ORDER BY s.fullName ASC
            """,
            (club_id,),
        )


class MembershipRepository(BaseRepository):
    def get_student_membership(self, student_id, club_id):
        return self.fetch_one(
            "SELECT * FROM Membership WHERE student_id = ? AND club_id = ? ORDER BY membershipID DESC LIMIT 1",
            (student_id, club_id),
        )

    def list_pending_queue(self, club_id):
        return self.fetch_all(
            """
            SELECT m.*, s.fullName, s.major, s.cohortYear, u.email
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            JOIN User u ON u.userID = s.userID
            WHERE m.club_id = ? AND m.status = 'PENDING'
            ORDER BY m.membershipID ASC
            """,
            (club_id,),
        )


class AnnouncementRepository(BaseRepository):
    def create(self, club_id, author_id, title, content, is_pinned=False):
        return self.execute(
            "INSERT INTO Announcement (club_id, author_id, title, content, publishDate, isPinned) VALUES (?, ?, ?, ?, datetime('now'), ?)",
            (club_id, author_id, title, content, 1 if is_pinned else 0),
        )

    def toggle_pin(self, announcement_id, club_id, is_pinned=True):
        with self.transaction() as conn:
            conn.execute(
                "UPDATE Announcement SET isPinned = ? WHERE announcementID = ? AND club_id = ?",
                (1 if is_pinned else 0, announcement_id, club_id),
            )

    def list_by_club(self, club_id, limit=50):
        return self.fetch_all(
            "SELECT * FROM Announcement WHERE club_id = ? ORDER BY isPinned DESC, publishDate DESC LIMIT ?",
            (club_id, limit),
        )

    def delete(self, announcement_id, club_id):
        with self.transaction() as conn:
            conn.execute(
                "DELETE FROM Announcement WHERE announcementID = ? AND club_id = ?",
                (announcement_id, club_id),
            )


class BudgetRepository(BaseRepository):
    def insert_entry(self, club_id, treasurer_id, entry_type, amount, allocation, note, entry_date):
        return self.execute(
            """
            INSERT INTO BudgetEntry (club_id, treasurer_id, entryType, amount, allocation, note, description, entryDate)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (club_id, treasurer_id, entry_type, amount, allocation, note, allocation, entry_date),
        )

    def list_by_club(self, club_id):
        return self.fetch_all(
            "SELECT * FROM BudgetEntry WHERE club_id = ? ORDER BY entryID DESC",
            (club_id,),
        )

    def compute_derived_summary(self, club_id):
        row = self.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE 0 END), 0.0) AS addedAllocations,
                COALESCE(SUM(CASE WHEN entryType = 'EXPENSE' THEN amount ELSE 0 END), 0.0) AS totalExpenses
            FROM BudgetEntry
            WHERE club_id = ?
            """,
            (club_id,),
        )
        total_alloc = 5000.0 + (row["addedAllocations"] if row else 0.0)
        total_exp = row["totalExpenses"] if row else 0.0
        return {
            "totalAllocations": round(total_alloc, 2),
            "totalExpenses": round(total_exp, 2),
            "budgetBalance": round(total_alloc - total_exp, 2),
        }


class QuestionAnswerRepository(BaseRepository):
    def insert_question(self, club_id, student_id, question_text):
        return self.execute(
            "INSERT INTO QuestionAnswer (club_id, student_id, questionText, askedDate, isResolved, isHidden) VALUES (?, ?, ?, datetime('now'), 0, 0)",
            (club_id, student_id, question_text),
        )

    def record_answer(self, qa_id, club_id, officer_id, answer_text):
        with self.transaction() as conn:
            conn.execute(
                "UPDATE QuestionAnswer SET officer_id = ?, answerText = ?, answeredDate = datetime('now') WHERE qaID = ? AND club_id = ?",
                (officer_id, answer_text, qa_id, club_id),
            )

    def set_resolved(self, qa_id, club_id, is_resolved=True):
        with self.transaction() as conn:
            conn.execute(
                "UPDATE QuestionAnswer SET isResolved = ? WHERE qaID = ? AND club_id = ?",
                (1 if is_resolved else 0, qa_id, club_id),
            )

    def hide_post(self, qa_id):
        with self.transaction() as conn:
            conn.execute("UPDATE QuestionAnswer SET isHidden = 1 WHERE qaID = ?", (qa_id,))

    def list_by_club(self, club_id):
        return self.fetch_all(
            "SELECT * FROM QuestionAnswer WHERE club_id = ? AND isHidden = 0 ORDER BY askedDate DESC",
            (club_id,),
        )


class ClubCharterRepository(BaseRepository):
    def is_name_available(self, name):
        row = self.fetch_one("SELECT charterID FROM ClubCharterRequest WHERE LOWER(proposedClubName) = LOWER(?)", (name,))
        return row is None

    def list_by_founder(self, founder_id):
        return self.fetch_all(
            "SELECT * FROM ClubCharterRequest WHERE founder_id = ? ORDER BY submittedAt DESC",
            (founder_id,),
        )
