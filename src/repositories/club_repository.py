"""
[B1C-04] Club, Membership, Content, Budget, Q&A & Charter Repositories
Owner: Ahmad Magdy (202400517)
Repository classes isolating SQLite persistence for the club domain.
"""

from src.db import get_db_connection, write_transaction

try:
    from src.repositories.base_repository import BaseRepository
except ImportError:
    class BaseRepository:
        def __init__(self, db_manager=None):
            self.db_manager = db_manager

        def _open_connection(self):
            return get_db_connection()

        def fetch_one(self, sql, params=(), conn=None):
            if conn is not None:
                row = conn.execute(sql, params).fetchone()
                return dict(row) if row else None
            c = self._open_connection()
            try:
                row = c.execute(sql, params).fetchone()
                return dict(row) if row else None
            finally:
                c.close()

        def fetch_all(self, sql, params=(), conn=None):
            if conn is not None:
                rows = conn.execute(sql, params).fetchall()
                return [dict(r) for r in rows]
            c = self._open_connection()
            try:
                rows = c.execute(sql, params).fetchall()
                return [dict(r) for r in rows]
            finally:
                c.close()

        def execute(self, sql, params=(), conn=None):
            if conn is not None:
                cur = conn.execute(sql, params)
                return cur.lastrowid if cur.lastrowid else cur.rowcount
            with write_transaction() as tx:
                cur = tx.execute(sql, params)
                return cur.lastrowid if cur.lastrowid else cur.rowcount

        def transaction(self):
            return write_transaction()


STARTING_CLUB_BUDGET = 5000.0
VALID_CLUB_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")


def _ensure_rating_table(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS ClubRating (
            ratingID INTEGER PRIMARY KEY AUTOINCREMENT,
            club_id INTEGER NOT NULL,
            student_id TEXT NOT NULL,
            rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            UNIQUE(club_id, student_id),
            FOREIGN KEY (club_id) REFERENCES Club(clubID) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES Student(studentID) ON DELETE CASCADE
        )
        """
    )


def _ensure_budget_columns(conn):
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(BudgetEntry)").fetchall()}
    if "allocation" not in cols:
        conn.execute("ALTER TABLE BudgetEntry ADD COLUMN allocation TEXT NOT NULL DEFAULT ''")
    if "note" not in cols:
        conn.execute("ALTER TABLE BudgetEntry ADD COLUMN note TEXT DEFAULT ''")


class ClubRepository(BaseRepository):
    @property
    def table_name(self) -> str:
        return "Club"

    def list_clubs(self, category=None, search=None):
        sql = """
            SELECT
                c.*,
                (SELECT COUNT(*) FROM Membership m
                 WHERE m.club_id = c.clubID AND m.status = 'ACTIVE') AS activeMemberCount,
                (SELECT COALESCE(SUM(r.rating), 0) FROM ClubRating r
                 WHERE r.club_id = c.clubID) AS ratingSum,
                (SELECT COUNT(*) FROM ClubRating r
                 WHERE r.club_id = c.clubID) AS ratingCount,
                (SELECT s.fullName FROM Membership m
                 JOIN Student s ON s.studentID = m.student_id
                 WHERE m.club_id = c.clubID
                   AND m.status = 'ACTIVE'
                   AND LOWER(m.officerRoleTitle) = 'president'
                 LIMIT 1) AS presidentName
            FROM Club c
            WHERE 1=1
        """
        params = []
        if category and category.strip().upper() in VALID_CLUB_CATEGORIES:
            sql += " AND c.category = ?"
            params.append(category.strip().upper())
        if search and search.strip():
            term = f"%{search.strip()}%"
            sql += " AND (c.name LIKE ? OR c.mission LIKE ? OR c.category LIKE ?)"
            params.extend([term, term, term])
        sql += " ORDER BY c.name ASC"

        conn = self._open_connection()
        try:
            _ensure_rating_table(conn)
            return self.fetch_all(sql, params, conn=conn)
        finally:
            conn.close()

    def get_by_id(self, club_id):
        conn = self._open_connection()
        try:
            _ensure_rating_table(conn)
            club = self.fetch_one(
                """
                SELECT
                    c.*,
                    (SELECT COUNT(*) FROM Membership m
                     WHERE m.club_id = c.clubID AND m.status = 'ACTIVE') AS activeMemberCount,
                    (SELECT COALESCE(SUM(r.rating), 0) FROM ClubRating r
                     WHERE r.club_id = c.clubID) AS ratingSum,
                    (SELECT COUNT(*) FROM ClubRating r
                     WHERE r.club_id = c.clubID) AS ratingCount
                FROM Club c
                WHERE c.clubID = ?
                """,
                (club_id,),
                conn=conn,
            )
            if club is None:
                return None
            club["officers"] = self.get_officers(club_id, conn=conn)
            return club
        finally:
            conn.close()

    def get_recruitment_status(self, club_id):
        row = self.fetch_one("SELECT recruitmentStatus FROM Club WHERE clubID = ?", (club_id,))
        return row["recruitmentStatus"] if row else None

    def get_officers(self, club_id, conn=None):
        return self.fetch_all(
            """
            SELECT m.membershipID, m.student_id, m.officerRoleTitle,
                   m.committeeAssigned, m.joinDate,
                   s.fullName, s.major, s.cohortYear, s.profilePicture
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            WHERE m.club_id = ?
              AND m.status = 'ACTIVE'
              AND m.officerRoleTitle IS NOT NULL
              AND TRIM(m.officerRoleTitle) != ''
            ORDER BY s.fullName ASC
            """,
            (club_id,),
            conn=conn,
        )

    def get_active_members(self, club_id):
        return self.fetch_all(
            """
            SELECT m.membershipID, m.student_id, m.club_id, m.officerRoleTitle,
                   m.committeeAssigned, m.status, m.joinDate,
                   s.fullName, s.major, s.cohortYear, s.profilePicture
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            WHERE m.club_id = ? AND m.status = 'ACTIVE'
            ORDER BY s.fullName ASC
            """,
            (club_id,),
        )

    def update_showcase(self, club_id, mission, vision, schedule, email):
        with self.transaction() as conn:
            row = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if row is None:
                raise LookupError("Club not found.")
            self.execute(
                """
                UPDATE Club
                SET mission = ?, vision = ?, meetingSchedule = ?, contactEmail = ?
                WHERE clubID = ?
                """,
                (mission, vision, schedule, email, club_id),
                conn=conn,
            )
        return self.get_by_id(club_id)

    def set_recruitment(self, club_id, status):
        with self.transaction() as conn:
            row = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if row is None:
                raise LookupError("Club not found.")
            self.execute(
                "UPDATE Club SET recruitmentStatus = ? WHERE clubID = ?",
                (status, club_id),
                conn=conn,
            )
        return self.get_by_id(club_id)

    def update_banner(self, club_id, banner_path):
        with self.transaction() as conn:
            row = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if row is None:
                raise LookupError("Club not found.")
            self.execute(
                "UPDATE Club SET bannerImage = ? WHERE clubID = ?",
                (banner_path, club_id),
                conn=conn,
            )
        return self.get_by_id(club_id)

    def rate_club(self, club_id, student_id, rating_val):
        with self.transaction() as conn:
            _ensure_rating_table(conn)
            member = self.fetch_one(
                "SELECT status, officerRoleTitle FROM Membership WHERE club_id = ? AND student_id = ? AND status = 'ACTIVE'",
                (club_id, student_id),
                conn=conn,
            )
            if member is None:
                raise PermissionError("Only enrolled club members can rate this club.")
            if member["officerRoleTitle"] and member["officerRoleTitle"].strip():
                raise PermissionError("Officers cannot rate their own club.")

            self.execute(
                """
                INSERT INTO ClubRating (club_id, student_id, rating)
                VALUES (?, ?, ?)
                ON CONFLICT(club_id, student_id) DO UPDATE SET rating = excluded.rating
                """,
                (club_id, student_id, rating_val),
                conn=conn,
            )
            summary = self.fetch_one(
                "SELECT COALESCE(SUM(rating), 0) AS ratingSum, COUNT(*) AS ratingCount FROM ClubRating WHERE club_id = ?",
                (club_id,),
                conn=conn,
            )
            return {
                "club_id": club_id,
                "rating": rating_val,
                "ratingSum": summary["ratingSum"],
                "ratingCount": summary["ratingCount"],
            }


class MembershipRepository(BaseRepository):
    @property
    def table_name(self) -> str:
        return "Membership"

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
    @property
    def table_name(self) -> str:
        return "Announcement"

    def create(self, club_id, author_id, title, content, is_pinned=False):
        pinned_val = 1 if is_pinned else 0
        with self.transaction() as conn:
            club = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if club is None:
                raise LookupError("Club not found.")

            new_id = self.execute(
                """
                INSERT INTO Announcement (club_id, author_id, title, content, publishDate, isPinned)
                VALUES (?, ?, ?, ?, datetime('now'), ?)
                """,
                (club_id, author_id, title, content, pinned_val),
                conn=conn,
            )
            return self.fetch_one(
                """
                SELECT a.*, s.fullName AS authorName, m.officerRoleTitle
                FROM Announcement a
                JOIN Student s ON s.studentID = a.author_id
                LEFT JOIN Membership m
                  ON m.student_id = a.author_id AND m.club_id = a.club_id AND m.status = 'ACTIVE'
                WHERE a.announcementID = ?
                """,
                (new_id,),
                conn=conn,
            )

    def toggle_pin(self, announcement_id, club_id, is_pinned=True):
        pinned_val = 1 if is_pinned else 0
        with self.transaction() as conn:
            row = self.fetch_one(
                "SELECT announcementID FROM Announcement WHERE announcementID = ? AND club_id = ?",
                (announcement_id, club_id),
                conn=conn,
            )
            if row is None:
                raise LookupError("Announcement not found in this club.")

            self.execute(
                "UPDATE Announcement SET isPinned = ? WHERE announcementID = ?",
                (pinned_val, announcement_id),
                conn=conn,
            )
            return self.fetch_one(
                "SELECT * FROM Announcement WHERE announcementID = ?",
                (announcement_id,),
                conn=conn,
            )

    def list_by_club(self, club_id, limit=50):
        return self.fetch_all(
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
        )

    def delete(self, announcement_id, club_id):
        with self.transaction() as conn:
            row = self.fetch_one(
                "SELECT announcementID FROM Announcement WHERE announcementID = ? AND club_id = ?",
                (announcement_id, club_id),
                conn=conn,
            )
            if row is None:
                raise LookupError("Announcement not found in this club.")

            self.execute("DELETE FROM Announcement WHERE announcementID = ?", (announcement_id,), conn=conn)
            return {"deleted": True, "announcementID": announcement_id}


class BudgetRepository(BaseRepository):
    @property
    def table_name(self) -> str:
        return "BudgetEntry"

    def insert_entry(self, club_id, treasurer_id, entry_type, amount, allocation, note, entry_date):
        with self.transaction() as conn:
            _ensure_budget_columns(conn)
            club = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if club is None:
                raise LookupError("Club not found.")

            new_id = self.execute(
                """
                INSERT INTO BudgetEntry (club_id, treasurer_id, entryType, amount, allocation, note, description, entryDate)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (club_id, treasurer_id, entry_type, amount, allocation, note, allocation, entry_date),
                conn=conn,
            )
            return self.fetch_one(
                """
                SELECT b.*, s.fullName AS treasurerName
                FROM BudgetEntry b
                JOIN Student s ON s.studentID = b.treasurer_id
                WHERE b.entryID = ?
                """,
                (new_id,),
                conn=conn,
            )

    def delete_entry(self, entry_id, club_id):
        with self.transaction() as conn:
            row = self.fetch_one(
                "SELECT entryID FROM BudgetEntry WHERE entryID = ? AND club_id = ?",
                (entry_id, club_id),
                conn=conn,
            )
            if row is None:
                raise LookupError("Budget entry not found in this club.")
            self.execute("DELETE FROM BudgetEntry WHERE entryID = ?", (entry_id,), conn=conn)

    def list_by_club(self, club_id):
        conn = self._open_connection()
        try:
            _ensure_budget_columns(conn)
            return self.fetch_all(
                """
                SELECT b.*, s.fullName AS treasurerName
                FROM BudgetEntry b
                JOIN Student s ON s.studentID = b.treasurer_id
                WHERE b.club_id = ?
                ORDER BY b.entryID DESC
                """,
                (club_id,),
                conn=conn,
            )
        finally:
            conn.close()

    def compute_derived_summary(self, club_id):
        row = self.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE 0 END), 0.0) AS addedAllocations,
                COALESCE(SUM(CASE WHEN entryType = 'EXPENSE' THEN amount ELSE 0 END), 0.0) AS totalExpenses,
                COUNT(*) AS entryCount
            FROM BudgetEntry
            WHERE club_id = ?
            """,
            (club_id,),
        )
        total_alloc = STARTING_CLUB_BUDGET + (row["addedAllocations"] if row else 0.0)
        total_exp = row["totalExpenses"] if row else 0.0
        return {
            "totalAllocations": round(total_alloc, 2),
            "totalExpenses": round(total_exp, 2),
            "budgetBalance": round(total_alloc - total_exp, 2),
            "entryCount": row["entryCount"] if row else 0,
        }


class QuestionAnswerRepository(BaseRepository):
    @property
    def table_name(self) -> str:
        return "QuestionAnswer"

    def insert_question(self, club_id, student_id, question_text):
        with self.transaction() as conn:
            club = self.fetch_one("SELECT clubID FROM Club WHERE clubID = ?", (club_id,), conn=conn)
            if club is None:
                raise LookupError("Club not found.")

            new_id = self.execute(
                """
                INSERT INTO QuestionAnswer (club_id, student_id, questionText, askedDate, isResolved, isHidden)
                VALUES (?, ?, ?, datetime('now'), 0, 0)
                """,
                (club_id, student_id, question_text),
                conn=conn,
            )
            return self.fetch_one(
                """
                SELECT q.*, s.fullName AS studentName
                FROM QuestionAnswer q
                JOIN Student s ON s.studentID = q.student_id
                WHERE q.qaID = ?
                """,
                (new_id,),
                conn=conn,
            )

    def record_answer(self, qa_id, club_id, officer_id, answer_text):
        with self.transaction() as conn:
            row = self.fetch_one(
                "SELECT * FROM QuestionAnswer WHERE qaID = ? AND club_id = ?",
                (qa_id, club_id),
                conn=conn,
            )
            if row is None:
                raise LookupError("Q&A thread not found in this club.")
            if row["isHidden"]:
                raise ValueError("Cannot answer a hidden Q&A post.")

            self.execute(
                """
                UPDATE QuestionAnswer
                SET officer_id = ?, answerText = ?, answeredDate = datetime('now')
                WHERE qaID = ?
                """,
                (officer_id, answer_text, qa_id),
                conn=conn,
            )
            return self.fetch_one(
                """
                SELECT q.*,
                       s.fullName AS studentName,
                       off_s.fullName AS officerName,
                       m.officerRoleTitle
                FROM QuestionAnswer q
                JOIN Student s ON s.studentID = q.student_id
                LEFT JOIN Student off_s ON off_s.studentID = q.officer_id
                LEFT JOIN Membership m
                  ON m.student_id = q.officer_id AND m.club_id = q.club_id AND m.status = 'ACTIVE'
                WHERE q.qaID = ?
                """,
                (qa_id,),
                conn=conn,
            )

    def set_resolved(self, qa_id, club_id, is_resolved=True):
        with self.transaction() as conn:
            row = self.fetch_one(
                "SELECT * FROM QuestionAnswer WHERE qaID = ? AND club_id = ?",
                (qa_id, club_id),
                conn=conn,
            )
            if row is None:
                raise LookupError("Q&A thread not found in this club.")
            if is_resolved and not (row["answerText"] and row["answerText"].strip()):
                raise ValueError("Cannot mark a question as resolved before it has an answer.")

            self.execute(
                "UPDATE QuestionAnswer SET isResolved = ? WHERE qaID = ?",
                (1 if is_resolved else 0, qa_id),
                conn=conn,
            )
            return self.fetch_one("SELECT * FROM QuestionAnswer WHERE qaID = ?", (qa_id,), conn=conn)

    def hide_post(self, qa_id, admin_user_id, rationale, ip_address=None):
        from src.models.audit_log import AuditLog

        with self.transaction() as conn:
            row = self.fetch_one("SELECT qaID FROM QuestionAnswer WHERE qaID = ?", (qa_id,), conn=conn)
            if row is None:
                raise LookupError("Q&A thread not found.")
            self.execute("UPDATE QuestionAnswer SET isHidden = 1 WHERE qaID = ?", (qa_id,), conn=conn)
            AuditLog.record(
                user_id=admin_user_id,
                action_type="POST_HIDDEN",
                target_entity=f"QuestionAnswer:{qa_id}",
                details=rationale,
                ip_address=ip_address,
                conn=conn,
            )
            return {"qaID": qa_id, "isHidden": 1}

    def list_by_club(self, club_id, include_hidden=False, resolved_filter=None):
        sql = """
            SELECT q.*,
                   s.fullName AS studentName,
                   off_s.fullName AS officerName,
                   m.officerRoleTitle
            FROM QuestionAnswer q
            JOIN Student s ON s.studentID = q.student_id
            LEFT JOIN Student off_s ON off_s.studentID = q.officer_id
            LEFT JOIN Membership m
              ON m.student_id = q.officer_id AND m.club_id = q.club_id AND m.status = 'ACTIVE'
            WHERE q.club_id = ?
        """
        params = [club_id]
        if not include_hidden:
            sql += " AND q.isHidden = 0"
        if resolved_filter is not None:
            sql += " AND q.isResolved = ?"
            params.append(1 if resolved_filter else 0)
        sql += " ORDER BY q.isResolved ASC, q.askedDate DESC, q.qaID DESC"
        return self.fetch_all(sql, params)

    def list_all_for_moderation(self, include_hidden=True, club_id=None):
        sql = """
            SELECT q.*, s.fullName AS studentName, s.fullName AS askerName, c.name AS clubName
            FROM QuestionAnswer q
            JOIN Student s ON s.studentID = q.student_id
            JOIN Club c ON c.clubID = q.club_id
            WHERE 1=1
        """
        params = []
        if not include_hidden:
            sql += " AND q.isHidden = 0"
        if club_id is not None:
            sql += " AND q.club_id = ?"
            params.append(club_id)
        sql += " ORDER BY q.askedDate DESC, q.qaID DESC"
        return self.fetch_all(sql, params)


class ClubCharterRepository(BaseRepository):
    @property
    def table_name(self) -> str:
        return "ClubCharterRequest"

    def is_name_available(self, name):
        row = self.fetch_one(
            "SELECT charterID FROM ClubCharterRequest WHERE LOWER(proposedClubName) = LOWER(?)",
            (name,),
        )
        return row is None

    def list_by_founder(self, founder_id):
        return self.fetch_all(
            "SELECT * FROM ClubCharterRequest WHERE founder_id = ? ORDER BY submittedAt DESC",
            (founder_id,),
        )


__all__ = [
    "ClubRepository",
    "MembershipRepository",
    "AnnouncementRepository",
    "BudgetRepository",
    "QuestionAnswerRepository",
    "ClubCharterRepository",
]
