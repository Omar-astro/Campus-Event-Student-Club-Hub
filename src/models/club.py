
import io
from PIL import Image, UnidentifiedImageError
from src.db import get_db_connection, write_transaction


VALID_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")
VALID_RECRUITMENT = ("OPEN", "BY_APPLICATION", "CLOSED")
MAX_BANNER_BYTES = 2 * 1024 * 1024  # 2 MB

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


class Club:

    @staticmethod
    def listClubs(category=None, search=None):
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
            _ensure_rating_table(conn)
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    @staticmethod
    def getById(club_id):
        conn = get_db_connection()
        try:
            _ensure_rating_table(conn)
            row = conn.execute(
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

    # Bonus FR: Enrolled non-officer member rates the club (1..5)
    @staticmethod
    def rateClub(club_id, student_id, rating):
        try:
            val = int(rating)
        except (TypeError, ValueError):
            raise ValueError("Rating must be a number between 1 and 5.")
        if val < 1 or val > 5:
            raise ValueError("Rating must be between 1 and 5.")

        with write_transaction() as conn:
            _ensure_rating_table(conn)
            member = conn.execute(
                "SELECT status, officerRoleTitle FROM Membership WHERE club_id = ? AND student_id = ? AND status = 'ACTIVE'",
                (club_id, student_id),
            ).fetchone()
            if member is None:
                raise PermissionError("Only enrolled club members can rate this club.")
            if member["officerRoleTitle"] and member["officerRoleTitle"].strip():
                raise PermissionError("Officers cannot rate their own club.")

            conn.execute(
                """
                INSERT INTO ClubRating (club_id, student_id, rating)
                VALUES (?, ?, ?)
                ON CONFLICT(club_id, student_id) DO UPDATE SET rating = excluded.rating
                """,
                (club_id, student_id, val),
            )
            summary = conn.execute(
                "SELECT COALESCE(SUM(rating), 0) AS ratingSum, COUNT(*) AS ratingCount FROM ClubRating WHERE club_id = ?",
                (club_id,),
            ).fetchone()
            return {"club_id": club_id, "rating": val, "ratingSum": summary["ratingSum"], "ratingCount": summary["ratingCount"]}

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

    # Bonus FR: Enrolled non-officer member rates the club (1..5)
    @staticmethod
    def rateClub(club_id, student_id, rating):
        try:
            val = int(rating)
        except (TypeError, ValueError):
            raise ValueError("Rating must be a number between 1 and 5.")
        if val < 1 or val > 5:
            raise ValueError("Rating must be between 1 and 5.")

        with write_transaction() as conn:
            _ensure_rating_table(conn)
            member = conn.execute(
                "SELECT status, officerRoleTitle FROM Membership WHERE club_id = ? AND student_id = ? AND status = 'ACTIVE'",
                (club_id, student_id),
            ).fetchone()
            if member is None:
                raise PermissionError("Only enrolled club members can rate this club.")
            if member["officerRoleTitle"] and member["officerRoleTitle"].strip():
                raise PermissionError("Officers cannot rate their own club.")

            conn.execute(
                """
                INSERT INTO ClubRating (club_id, student_id, rating)
                VALUES (?, ?, ?)
                ON CONFLICT(club_id, student_id) DO UPDATE SET rating = excluded.rating
                """,
                (club_id, student_id, val),
            )
            summary = conn.execute(
                "SELECT COALESCE(SUM(rating), 0) AS ratingSum, COUNT(*) AS ratingCount FROM ClubRating WHERE club_id = ?",
                (club_id,),
            ).fetchone()
            return {"club_id": club_id, "rating": val, "ratingSum": summary["ratingSum"], "ratingCount": summary["ratingCount"]}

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

    # Bonus FR: Enrolled non-officer member rates the club (1..5)
    @staticmethod
    def rateClub(club_id, student_id, rating):
        try:
            val = int(rating)
        except (TypeError, ValueError):
            raise ValueError("Rating must be a number between 1 and 5.")
        if val < 1 or val > 5:
            raise ValueError("Rating must be between 1 and 5.")

        with write_transaction() as conn:
            _ensure_rating_table(conn)
            member = conn.execute(
                "SELECT status, officerRoleTitle FROM Membership WHERE club_id = ? AND student_id = ? AND status = 'ACTIVE'",
                (club_id, student_id),
            ).fetchone()
            if member is None:
                raise PermissionError("Only enrolled club members can rate this club.")
            if member["officerRoleTitle"] and member["officerRoleTitle"].strip():
                raise PermissionError("Officers cannot rate their own club.")

            conn.execute(
                """
                INSERT INTO ClubRating (club_id, student_id, rating)
                VALUES (?, ?, ?)
                ON CONFLICT(club_id, student_id) DO UPDATE SET rating = excluded.rating
                """,
                (club_id, student_id, val),
            )
            summary = conn.execute(
                "SELECT COALESCE(SUM(rating), 0) AS ratingSum, COUNT(*) AS ratingCount FROM ClubRating WHERE club_id = ?",
                (club_id,),
            ).fetchone()
            return {"club_id": club_id, "rating": val, "ratingSum": summary["ratingSum"], "ratingCount": summary["ratingCount"]}
