from datetime import date
import sqlite3
from src.db import get_db_connection, write_transaction

class ClubNotFoundError(Exception):
    pass

class RecruitmentClosedError(Exception):
    pass

class DuplicateMembershipError(Exception):
    pass


class Membership:
    @staticmethod
    def getStudentClubMembership(student_id, club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT * FROM Membership
                WHERE student_id = ? AND club_id = ?
                ORDER BY membershipID DESC
                LIMIT 1
                """,
                (student_id, club_id),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

            