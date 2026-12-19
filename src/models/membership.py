from datetime import date
import sqlite3
from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog

class MembershipError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code

def _count_officers(conn, club_id):
    row = conn.execute(
        """
        SELECT COUNT(*) AS cnt FROM Membership
        WHERE club_id = ? AND status = 'ACTIVE'
          AND officerRoleTitle IS NOT NULL AND TRIM(officerRoleTitle) != ''
        """,
        (club_id,),
    ).fetchone()
    return row["cnt"]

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

    @staticmethod
    def getById(membership_id):
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM Membership WHERE membershipID = ?", (membership_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


   #### [PH-59] Apply to join a club (FR-10)

    @staticmethod
    def apply(student_id, club_id, committee_preference, statement):
        pref = (committee_preference or "").strip()
        stmt = (statement or "").strip()

        with write_transaction() as conn:
            club = conn.execute("SELECT clubID, recruitmentStatus FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if club is None:
                raise MembershipError("Club not found. (check your spelling)", 404)
            if club["recruitmentStatus"] == "CLOSED":
                raise MembershipError("This club is currently closed for recruitment:(", 403)

            existing = conn.execute(
                "SELECT status FROM Membership WHERE student_id = ? AND club_id = ? AND status IN ('ACTIVE', 'PENDING')",
                (student_id, club_id),
            ).fetchone()
            if existing:
                msg = "You are already a member of this club bruh" if existing["status"] == "ACTIVE" else "You already have a pending application for this club."
                raise MembershipError(msg, 409)

            if club["recruitmentStatus"] == "OPEN":
                status, join_date, assigned = "ACTIVE", date.today().isoformat(), (pref or None)
            else:
                status, join_date, assigned = "PENDING", None, None

            try:
                cur = conn.execute(
                    """
                    INSERT INTO Membership (student_id, club_id, committeeAssigned, committeePreference, statement, status, joinDate)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (student_id, club_id, assigned, pref, stmt, status, join_date),
                )
            except sqlite3.IntegrityError:
                raise MembershipError("Duplicate pending applications is NOT allowed.", 409)

            row = conn.execute("SELECT * FROM Membership WHERE membershipID = ?", (cur.lastrowid,)).fetchone()
            return dict(row)


        # [PH-60] Officer check, pending queue & atomic review decision (FR-11, NFR-5)

    @staticmethod
    def isOfficer(student_id, club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT 1 FROM Membership
                WHERE student_id = ? AND club_id = ? AND status = 'ACTIVE'
                  AND officerRoleTitle IS NOT NULL AND TRIM(officerRoleTitle) != ''
                LIMIT 1
                """,
                (student_id, club_id),
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    @staticmethod
    def getPendingQueue(club_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT m.membershipID, m.student_id, m.club_id, m.committeePreference, m.statement, m.status,
                       s.fullName, s.major, s.cohortYear, u.email
                FROM Membership m
                JOIN Student s ON s.studentID = m.student_id
                JOIN User u ON u.userID = s.userID
                WHERE m.club_id = ? AND m.status = 'PENDING'
                ORDER BY m.membershipID ASC
                """,
                (club_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    @staticmethod
    def decide(membership_id, club_id, decision, committee_assigned=None, review_note=None):
        decision = (decision or "").strip().upper()
        if decision not in ("APPROVE", "REJECT"):
            raise MembershipError("Decision must be APPROVE or REJECT.", 400)

        with write_transaction() as conn:
            row = conn.execute(
                """
                SELECT m.*, s.fullName, u.email, c.name AS clubName
                FROM Membership m
                JOIN Student s ON s.studentID = m.student_id
                JOIN User u ON u.userID = s.userID
                JOIN Club c ON c.clubID = m.club_id
                WHERE m.membershipID = ? AND m.club_id = ?
                """,
                (membership_id, club_id),
            ).fetchone()
            if row is None:
                raise MembershipError("Application not found.", 404)
            if row["status"] != "PENDING":
                raise MembershipError("Application already in process", 409)

            if decision == "APPROVE":
                new_status = "ACTIVE"
                join_date = date.today().isoformat()
                assigned = (committee_assigned or "").strip() or row["committeePreference"] or None
            else:
                new_status = "REJECTED"
                join_date = None
                assigned = None

            note = (review_note or "").strip() or None
            conn.execute(
                "UPDATE Membership SET status = ?, committeeAssigned = ?, joinDate = ?, reviewNote = ? WHERE membershipID = ?",
                (new_status, assigned, join_date, note, membership_id),
            )

            updated = dict(conn.execute("SELECT * FROM Membership WHERE membershipID = ?", (membership_id,)).fetchone())
            updated["applicantName"] = row["fullName"]
            updated["applicantEmail"] = row["email"]
            updated["clubName"] = row["clubName"]
            return updated


        # [PH-61] Member departure, offboarding & leadership handover (FR-12)

    @staticmethod
    def leave(student_id, club_id):
        with write_transaction() as conn:
            member = conn.execute(
                "SELECT membershipID, officerRoleTitle FROM Membership WHERE student_id = ? AND club_id = ? AND status = 'ACTIVE'",
                (student_id, club_id),
            ).fetchone()
            if member is None:
                raise MembershipError("Active membership not found.", 404)

            if member["officerRoleTitle"] and member["officerRoleTitle"].strip():
                if _count_officers(conn, club_id) <= 1:
                    raise MembershipError(
                        "Cannot leave: at least one active officer must remain assigned to the club :)",409,)

            conn.execute(
                "UPDATE Membership SET status = 'INACTIVE', officerRoleTitle = NULL WHERE membershipID = ?",
                (member["membershipID"],),
            )
            return {"club_id": club_id, "student_id": student_id, "status": "INACTIVE"}

    @staticmethod
    def offboardMember(acting_president_id, club_id, target_student_id, ip_address):
        with write_transaction() as conn:
            pres = conn.execute(
                """
                SELECT m.officerRoleTitle, s.userID
                FROM Membership m
                JOIN Student s ON s.studentID = m.student_id
                WHERE m.student_id = ? AND m.club_id = ? AND m.status = 'ACTIVE'
                """,
                (acting_president_id, club_id),
            ).fetchone()
            if pres is None or (pres["officerRoleTitle"] or "").strip().lower() != "president":
                raise MembershipError("Only the club President can offboard members.", 403)

            target = conn.execute(
                "SELECT membershipID FROM Membership WHERE student_id = ? AND club_id = ? AND status = 'ACTIVE'",
                (target_student_id, club_id),
            ).fetchone()
            if target is None:
                raise MembershipError("Target active member not found.", 404)

            if target_student_id == acting_president_id and _count_officers(conn, club_id) <= 1:
                raise MembershipError("Cannot offboard the sole remaining active officer.", 409)

            conn.execute(
                "UPDATE Membership SET status = 'INACTIVE', officerRoleTitle = NULL WHERE membershipID = ?",
                (target["membershipID"],),
            )
            AuditLog.record(
                pres["userID"],
                "MEMBER_OFFBOARDED",
                f"club:{club_id}",
                f"President {acting_president_id} offboarded {target_student_id}",
                ip_address,
                conn=conn,
            )
            return {"club_id": club_id, "student_id": target_student_id, "status": "INACTIVE"}

## Transffering roles

    @staticmethod
    def transferRole(outgoing_officer_id, club_id, successor_student_id, new_role_title, ip_address):
        role = (new_role_title or "").strip()
        if not role:
            raise MembershipError("Role title is required.", 400)
        if outgoing_officer_id == successor_student_id:
            raise MembershipError("Successor must be a different member.", 400)

        with write_transaction() as conn:
            outgoing = conn.execute(
                """
                SELECT m.membershipID, m.officerRoleTitle, s.userID
                FROM Membership m
                JOIN Student s ON s.studentID = m.student_id
                WHERE m.student_id = ? AND m.club_id = ? AND m.status = 'ACTIVE'
                """,
                (outgoing_officer_id, club_id),
            ).fetchone()
            if outgoing is None or (outgoing["officerRoleTitle"] or "").strip().lower() != role.lower():
                raise MembershipError(f"You do not hold the '{role}' role in this club.", 403)

            successor = conn.execute(
                "SELECT membershipID FROM Membership WHERE student_id = ? AND club_id = ? AND status = 'ACTIVE'",
                (successor_student_id, club_id),
            ).fetchone()
            if successor is None:
                raise MembershipError("Successor must be an active member of this club!", 404)

            conn.execute("UPDATE Membership SET officerRoleTitle = NULL WHERE membershipID = ?", (outgoing["membershipID"],))
            conn.execute("UPDATE Membership SET officerRoleTitle = ? WHERE membershipID = ?", (outgoing["officerRoleTitle"], successor["membershipID"]))

            AuditLog.record(
                outgoing["userID"],
                "LEADERSHIP_HANDOVER",
                f"club:{club_id}",
                f"Transferred {outgoing['officerRoleTitle']} from {outgoing_officer_id} to {successor_student_id}",
                ip_address,
                conn=conn,
            )
            return {
                "club_id": club_id,
                "roleTitle": outgoing["officerRoleTitle"],
                "fromStudentID": outgoing_officer_id,
                "toStudentID": successor_student_id,
            }
    