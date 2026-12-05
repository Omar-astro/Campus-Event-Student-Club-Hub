
from src.db import get_db_connection


VALID_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")

class Club:

    @staticmethod
    def listClubs(category=None, search=None):
        sql = """
            SELECT
                c.*,
                (SELECT COUNT(*) FROM Membership m
                 WHERE m.club_id = c.clubID AND m.status = 'ACTIVE') AS activeMemberCount,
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

        if category and category.strip().upper() in VALID_CATEGORIES:
            sql += " AND c.category = ?"
            params.append(category.strip().upper())

        if search and search.strip():
            term = f"%{search.strip()}%"
            sql += " AND (c.name LIKE ? OR c.mission LIKE ? OR c.category LIKE ?)"
            params.extend([term, term, term])

        sql += " ORDER BY c.name ASC"

        conn = get_db_connection()
        try:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

