
import io
from PIL import Image, UnidentifiedImageError
from src.db import get_db_connection, write_transaction


VALID_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")
VALID_RECRUITMENT = ("OPEN", "BY_APPLICATION", "CLOSED")
MAX_BANNER_BYTES = 2 * 1024 * 1024  # 2 MB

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

    @staticmethod
    def getById(club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT
                    c.*,
                    (SELECT COUNT(*) FROM Membership m
                     WHERE m.club_id = c.clubID AND m.status = 'ACTIVE') AS activeMemberCount
                FROM Club c
                WHERE c.clubID = ?
                """,
                (club_id,),
            ).fetchone()

            if row is None:
                return None

            club = dict(row)
            club["officers"] = Club.getOfficers(club_id)
            return club
        finally:
            conn.close()

# recruitment status check

    @staticmethod
    def isAccepting(club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT recruitmentStatus FROM Club WHERE clubID = ?",(club_id,),).fetchone()
            if row and row["recruitmentStatus"] in ("OPEN", "BY_APPLICATION"):
                return row["recruitmentStatus"]
            return False
        finally:
            conn.close()

#active memebrs for a club


    @staticmethod
    def getActiveMembers(club_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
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
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

# officers for the club
    @staticmethod
    def getOfficers(club_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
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
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # [P5-10] FR-13: Dynamically derived club budget balance
    @staticmethod
    def getBudgetBalance(club_id):
        from src.models.budget_entry import BudgetEntry
        return BudgetEntry.getBalance(club_id)

    # [P5-10] FR-15: Update club mission, vision, schedule & contact
    @staticmethod
    def updateShowcase(club_id, mission=None, vision=None, meeting_schedule=None, contact_email=None):
        clean_mission = (mission or "").strip()
        if not clean_mission:
            raise ValueError("Mission statement cannot be empty.")

        clean_vision = (vision or "").strip()
        clean_schedule = (meeting_schedule or "").strip()
        clean_email = (contact_email or "").strip()

        if len(clean_schedule) > 120:
            raise ValueError("Meeting schedule must be 120 characters or less.")
        if len(clean_email) > 100:
            raise ValueError("Contact email must be 100 characters or less.")

        with write_transaction() as conn:
            row = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if row is None:
                raise LookupError("Club not found.")

            conn.execute(
                """
                UPDATE Club
                SET mission = ?, vision = ?, meetingSchedule = ?, contactEmail = ?
                WHERE clubID = ?
                """,
                (clean_mission, clean_vision, clean_schedule, clean_email, club_id),
            )

        return Club.getById(club_id)

    # [P5-10] FR-15: Toggle club recruitment status
    @staticmethod
    def setRecruitment(club_id, status):
        clean_status = (status or "").strip().upper()
        if clean_status not in VALID_RECRUITMENT:
            raise ValueError("recruitmentStatus must be OPEN, BY_APPLICATION, or CLOSED.")

        with write_transaction() as conn:
            row = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if row is None:
                raise LookupError("Club not found.")

            conn.execute(
                "UPDATE Club SET recruitmentStatus = ? WHERE clubID = ?",
                (clean_status, club_id),
            )

        return Club.getById(club_id)

    # [P5-10] FR-15: Validate uploaded banner (< 2MB PNG/JPG) & save path
    @staticmethod
    def validateBanner(file_storage):
        if file_storage is None or not file_storage.filename:
            raise ValueError("Banner image file is required.")

        raw_bytes = file_storage.read()
        file_storage.seek(0)

        if not raw_bytes:
            raise ValueError("Uploaded file is empty.")
        if len(raw_bytes) > MAX_BANNER_BYTES:
            raise ValueError("Banner image must be smaller than 2 MB.")

        try:
            img = Image.open(io.BytesIO(raw_bytes))
            img.verify()
            fmt = (img.format or "").upper()
        except (UnidentifiedImageError, Exception):
            raise ValueError("Invalid image file. Only PNG and JPG are allowed.")

        if fmt not in ("PNG", "JPEG"):
            raise ValueError("Only PNG and JPG images are allowed.")

        return "png" if fmt == "PNG" else "jpg"

    @staticmethod
    def updateBanner(club_id, banner_path):
        with write_transaction() as conn:
            row = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if row is None:
                raise LookupError("Club not found.")

            conn.execute(
                "UPDATE Club SET bannerImage = ? WHERE clubID = ?",
                (banner_path, club_id),
            )

        return Club.getById(club_id)
