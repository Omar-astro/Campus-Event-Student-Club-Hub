# QuestionAnswer Domain Model (FR-14 & FR-20 Moderation support)
# Placeholder: P5-09

from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog


class QuestionAnswer:
    # Student posts a question on a club's public Q&A board
    @staticmethod
    def ask(club_id, student_id, question_text):
        clean_q = (question_text or "").strip()
        if not clean_q or len(clean_q) > 1000:
            raise ValueError("Question text is required and must be 1000 characters or less.")

        with write_transaction() as conn:
            club = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if club is None:
                raise LookupError("Club not found.")

            cur = conn.execute(
                """
                INSERT INTO QuestionAnswer (club_id, student_id, questionText, askedDate, isResolved, isHidden)
                VALUES (?, ?, ?, datetime('now'), 0, 0)
                """,
                (club_id, student_id, clean_q),
            )
            row = conn.execute(
                """
                SELECT q.*, s.fullName AS studentName
                FROM QuestionAnswer q
                JOIN Student s ON s.studentID = q.student_id
                WHERE q.qaID = ?
                """,
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    # Club officer answers a question
    @staticmethod
    def answer(qa_id, club_id, officer_id, answer_text):
        clean_ans = (answer_text or "").strip()
        if not clean_ans:
            raise ValueError("Answer text is required.")

        with write_transaction() as conn:
            row = conn.execute(
                "SELECT * FROM QuestionAnswer WHERE qaID = ? AND club_id = ?",
                (qa_id, club_id),
            ).fetchone()
            if row is None:
                raise LookupError("Q&A thread not found in this club.")
            if row["isHidden"]:
                raise ValueError("Cannot answer a hidden Q&A post.")

            conn.execute(
                """
                UPDATE QuestionAnswer
                SET officer_id = ?, answerText = ?, answeredDate = datetime('now')
                WHERE qaID = ?
                """,
                (officer_id, clean_ans, qa_id),
            )

            updated = conn.execute(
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
            ).fetchone()
            return dict(updated)

    # Mark a thread as resolved or reopen it
    @staticmethod
    def resolve(qa_id, club_id, is_resolved=True):
        with write_transaction() as conn:
            row = conn.execute(
                "SELECT * FROM QuestionAnswer WHERE qaID = ? AND club_id = ?",
                (qa_id, club_id),
            ).fetchone()
            if row is None:
                raise LookupError("Q&A thread not found in this club.")

            if is_resolved and not (row["answerText"] and row["answerText"].strip()):
                raise ValueError("Cannot mark a question as resolved before it has an answer.")

            resolved_val = 1 if is_resolved else 0
            conn.execute(
                "UPDATE QuestionAnswer SET isResolved = ? WHERE qaID = ?",
                (resolved_val, qa_id),
            )
            updated = conn.execute("SELECT * FROM QuestionAnswer WHERE qaID = ?", (qa_id,)).fetchone()
            return dict(updated)

    # Admin moderation helper (FR-20)
    @staticmethod
    def hide(qa_id, admin_user_id, rationale, ip_address=None):
        clean_reason = (rationale or "").strip() or "Hidden by administrator."
        with write_transaction() as conn:
            row = conn.execute("SELECT qaID FROM QuestionAnswer WHERE qaID = ?", (qa_id,)).fetchone()
            if row is None:
                raise LookupError("Q&A thread not found.")

            conn.execute("UPDATE QuestionAnswer SET isHidden = 1 WHERE qaID = ?", (qa_id,))
            AuditLog.record(
                user_id=admin_user_id,
                action_type="POST_HIDDEN",
                target_entity=f"QuestionAnswer:{qa_id}",
                details=clean_reason,
                ip_address=ip_address,
                conn=conn,
            )
            return {"qaID": qa_id, "isHidden": 1}

    # Public Q&A list for a club
    @staticmethod
    def listByClub(club_id, include_hidden=False, resolved_filter=None):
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

        conn = get_db_connection()
        try:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # Admin moderation list (FR-20)
    @staticmethod
    def listAllForModeration(include_hidden=True, club_id=None):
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

        conn = get_db_connection()
        try:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
