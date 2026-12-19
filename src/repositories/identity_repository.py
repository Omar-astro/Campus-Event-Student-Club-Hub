"""Bonus 1C (B1C-02): Identity, Student Profile, Reset Token, Admin & Audit Repositories."""

from datetime import datetime, timezone
import sqlite3

from src.repositories.base_repository import (
    BaseRepository,
    ConflictError,
    DatabaseError,
    InvariantViolationError,
    NotFoundError,
    RepositoryError,
)


def _is_integrity_error(exc: Exception) -> sqlite3.IntegrityError | None:
    if isinstance(exc, sqlite3.IntegrityError):
        return exc
    if isinstance(exc, DatabaseError) and isinstance(exc.__cause__, sqlite3.IntegrityError):
        return exc.__cause__
    return None


class AuditLogRepository(BaseRepository):
    """Persistence repository for AuditLog governance and security records."""

    @property
    def table_name(self) -> str:
        return "AuditLog"

    def insert_entry(
        self,
        user_id: int | None,
        action_type: str,
        target_entity: str,
        details: str | None = None,
        ip_address: str | None = None,
        timestamp: str | None = None,
        conn=None,
    ) -> int:
        ts = timestamp or datetime.now(timezone.utc).isoformat()
        return self.execute(
            """
            INSERT INTO AuditLog (user_id, actionType, targetEntity, details, ipAddress, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, action_type, target_entity, details, ip_address, ts),
            conn=conn,
        )

    def list_recent(
        self,
        limit: int = 100,
        action_type: str | None = None,
        target_entity: str | None = None,
    ) -> list[dict]:
        try:
            safe_limit = max(1, min(int(limit), 500))
        except (TypeError, ValueError):
            safe_limit = 100

        clauses = []
        params: list = []
        if isinstance(action_type, str) and action_type.strip():
            clauses.append("a.actionType = ?")
            params.append(action_type.strip())
        if isinstance(target_entity, str) and target_entity.strip():
            clauses.append("a.targetEntity = ?")
            params.append(target_entity.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(safe_limit)

        return self.fetch_all(
            f"""
            SELECT
                a.logID,
                a.user_id,
                u.email AS actorEmail,
                u.role AS actorRole,
                a.actionType,
                a.targetEntity,
                a.details,
                a.ipAddress,
                a.timestamp
            FROM AuditLog a
            LEFT JOIN User u ON u.userID = a.user_id
            {where_sql}
            ORDER BY a.timestamp DESC, a.logID DESC
            LIMIT ?
            """,
            params,
        )


class UserRepository(BaseRepository):
    """Persistence repository for User authentication accounts."""

    def __init__(self, db_manager=None, audit_repo: AuditLogRepository | None = None) -> None:
        super().__init__(db_manager=db_manager)
        self._audit_repo = audit_repo or AuditLogRepository(db_manager=db_manager)

    @property
    def table_name(self) -> str:
        return "User"

    def find_by_email(self, email: str, conn=None) -> dict | None:
        return self.fetch_one(
            "SELECT * FROM User WHERE email = ?",
            (email,),
            conn=conn,
        )

    def find_by_id(self, user_id: int, conn=None) -> dict | None:
        return self.fetch_one(
            "SELECT * FROM User WHERE userID = ?",
            (user_id,),
            conn=conn,
        )

    def create_student_with_user(
        self,
        email: str,
        password_hash: str,
        student_id: str,
        full_name: str,
        phone_number: str | None = None,
        major: str | None = None,
        cohort_year: int | None = None,
        bio: str | None = None,
        profile_picture: str | None = None,
    ) -> dict:
        try:
            with self.transaction() as conn:
                user_id = self.execute(
                    "INSERT INTO User (email, passwordHash, role, isVerified) VALUES (?, ?, 'STUDENT', 1)",
                    (email, password_hash),
                    conn=conn,
                )
                self.execute(
                    """
                    INSERT INTO Student (
                        studentID, userID, fullName, phoneNumber,
                        major, cohortYear, bio, profilePicture
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        user_id,
                        full_name,
                        phone_number,
                        major,
                        cohort_year,
                        bio,
                        profile_picture,
                    ),
                    conn=conn,
                )
                row = self.find_by_id(user_id, conn=conn)
                return row
        except (sqlite3.IntegrityError, DatabaseError) as exc:
            integrity = _is_integrity_error(exc)
            if integrity is not None:
                msg = str(integrity).lower()
                if "user.email" in msg or "email" in msg:
                    raise ConflictError("Email is already registered.") from exc
                if "student.studentid" in msg or "studentid" in msg:
                    raise ConflictError("Student ID is already registered.") from exc
                raise ConflictError("Account already exists.") from exc
            raise

    def increment_failed_attempts(
        self,
        user_id: int,
        failed_attempts: int,
        locked_until: str | None = None,
        record_lockout_audit: bool = False,
        ip_address: str | None = None,
    ) -> None:
        with self.transaction() as conn:
            self.execute(
                "UPDATE User SET failedAttempts = ?, lockedUntil = ? WHERE userID = ?",
                (failed_attempts, locked_until, user_id),
                conn=conn,
            )
            if record_lockout_audit:
                self._audit_repo.insert_entry(
                    user_id=user_id,
                    action_type="LOCKOUT",
                    target_entity=f"User:{user_id}",
                    details="Account locked for 15 minutes after 5 failed login attempts.",
                    ip_address=ip_address[:45] if isinstance(ip_address, str) else None,
                    conn=conn,
                )

    def reset_failed_attempts(self, user_id: int) -> None:
        self.execute(
            "UPDATE User SET failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
            (user_id,),
        )

    def update_password(self, user_id: int, password_hash: str) -> None:
        self.execute(
            "UPDATE User SET passwordHash = ? WHERE userID = ?",
            (password_hash, user_id),
        )


class StudentRepository(BaseRepository):
    """Persistence repository for Student profiles and dashboard aggregates."""

    @property
    def table_name(self) -> str:
        return "Student"

    def get_by_user_id(self, user_id: int, conn=None) -> dict | None:
        return self.fetch_one(
            "SELECT * FROM Student WHERE userID = ?",
            (user_id,),
            conn=conn,
        )

    def get_by_student_id(self, student_id: str, conn=None) -> dict | None:
        return self.fetch_one(
            "SELECT * FROM Student WHERE studentID = ?",
            (student_id,),
            conn=conn,
        )

    def update_profile(
        self,
        student_id: str,
        phone_number: str | None = None,
        major: str | None = None,
        cohort_year: int | None = None,
        bio: str | None = None,
    ) -> dict | None:
        with self.transaction() as conn:
            self.execute(
                """
                UPDATE Student
                SET phoneNumber = ?, major = ?, cohortYear = ?, bio = ?
                WHERE studentID = ?
                """,
                (phone_number, major, cohort_year, bio, student_id),
                conn=conn,
            )
            return self.get_by_student_id(student_id, conn=conn)

    def update_avatar(self, student_id: str, relative_path: str) -> dict | None:
        with self.transaction() as conn:
            self.execute(
                "UPDATE Student SET profilePicture = ? WHERE studentID = ?",
                (relative_path, student_id),
                conn=conn,
            )
            return self.get_by_student_id(student_id, conn=conn)

    def _safe_fetch_all(self, conn, sql: str, params: tuple = ()) -> list[dict]:
        try:
            return self.fetch_all(sql, params, conn=conn)
        except sqlite3.OperationalError:
            return []

    def fetch_dashboard_aggregates(self, student_id: str) -> dict:
        conn = self._open_connection()
        try:
            active_registrations = self._safe_fetch_all(
                conn,
                """
                SELECT r.registrationID, r.ticketCode, r.status, r.attendanceStatus, r.registrationDate,
                       e.eventID, e.title, e.category, e.eventDate, e.startTime, e.endTime,
                       e.posterImage, e.approvalStatus,
                       v.buildingName, v.roomNumber
                FROM EventRegistration r
                JOIN Event e ON r.event_id = e.eventID
                LEFT JOIN Venue v ON e.venue_id = v.venueID
                WHERE r.student_id = ? AND r.status = 'REGISTERED'
                ORDER BY e.eventDate ASC, e.startTime ASC
                """,
                (student_id,),
            )

            bookmarked_events = self._safe_fetch_all(
                conn,
                """
                SELECT b.bookmarkID, b.createdAt,
                       e.eventID, e.title, e.category, e.eventDate, e.startTime, e.endTime,
                       e.posterImage, e.approvalStatus,
                       v.buildingName, v.roomNumber
                FROM Bookmark b
                JOIN Event e ON b.event_id = e.eventID
                LEFT JOIN Venue v ON e.venue_id = v.venueID
                WHERE b.student_id = ?
                ORDER BY e.eventDate ASC, e.startTime ASC
                """,
                (student_id,),
            )

            club_memberships = self._safe_fetch_all(
                conn,
                """
                SELECT m.membershipID, m.officerRoleTitle, m.committeeAssigned, m.status, m.joinDate,
                       c.clubID, c.name, c.category, c.logo, c.recruitmentStatus
                FROM Membership m
                JOIN Club c ON m.club_id = c.clubID
                WHERE m.student_id = ? AND m.status IN ('ACTIVE', 'PENDING')
                ORDER BY m.status ASC, c.name ASC
                """,
                (student_id,),
            )

            announcements = self._safe_fetch_all(
                conn,
                """
                SELECT a.announcementID, a.club_id, a.title, a.content, a.publishDate, a.isPinned,
                       c.name AS clubName
                FROM Announcement a
                JOIN Club c ON a.club_id = c.clubID
                JOIN Membership m ON m.club_id = a.club_id
                WHERE m.student_id = ? AND m.status = 'ACTIVE'
                ORDER BY a.isPinned DESC, a.publishDate DESC
                """,
                (student_id,),
            )

            answered_qa = self._safe_fetch_all(
                conn,
                """
                SELECT q.qaID, q.club_id, q.questionText, q.answerText, q.askedDate, q.answeredDate,
                       c.name AS clubName
                FROM QuestionAnswer q
                JOIN Club c ON q.club_id = c.clubID
                WHERE q.student_id = ? AND q.isResolved = 1 AND q.isHidden = 0
                ORDER BY q.answeredDate DESC
                """,
                (student_id,),
            )

            discovery_recommendations = {"events": [], "clubs": []}
            if not active_registrations and not bookmarked_events and not club_memberships:
                rec_events = self._safe_fetch_all(
                    conn,
                    """
                    SELECT e.eventID, e.title, e.category, e.eventDate, e.startTime, e.posterImage,
                           v.buildingName, v.roomNumber
                    FROM Event e
                    LEFT JOIN Venue v ON e.venue_id = v.venueID
                    WHERE e.approvalStatus = 'APPROVED'
                    ORDER BY e.eventDate ASC, e.startTime ASC
                    LIMIT 4
                    """,
                )
                rec_clubs = self._safe_fetch_all(
                    conn,
                    """
                    SELECT clubID, name, category, logo, recruitmentStatus
                    FROM Club
                    WHERE recruitmentStatus IN ('OPEN', 'BY_APPLICATION')
                    ORDER BY name ASC
                    LIMIT 4
                    """,
                )
                discovery_recommendations = {
                    "events": rec_events,
                    "clubs": rec_clubs,
                }

            return {
                "active_registrations": active_registrations,
                "bookmarked_events": bookmarked_events,
                "club_memberships": club_memberships,
                "unread_announcements": {
                    "count": len(announcements),
                    "items": announcements,
                },
                "answered_qa_badges": {
                    "count": len(answered_qa),
                    "items": answered_qa,
                },
                "discovery_recommendations": discovery_recommendations,
            }
        finally:
            conn.close()


_ADMIN_SELECT_SQL = """
    SELECT
        wa.adminID,
        wa.userID,
        wa.adminStaffEmail,
        wa.departmentOffice,
        wa.permissionsLevel,
        u.email,
        u.role,
        u.isVerified,
        u.createdAt
    FROM WebsiteAdmin wa
    JOIN User u ON u.userID = wa.userID
"""


class WebsiteAdminRepository(BaseRepository):
    """Persistence repository for WebsiteAdmin accounts and Min-1 Admin invariant."""

    def __init__(self, db_manager=None, audit_repo: AuditLogRepository | None = None) -> None:
        super().__init__(db_manager=db_manager)
        self._audit_repo = audit_repo or AuditLogRepository(db_manager=db_manager)

    @property
    def table_name(self) -> str:
        return "WebsiteAdmin"

    @staticmethod
    def _hydrate_admin(data: dict | None) -> dict | None:
        if data is None:
            return None
        data["isActive"] = bool(data.get("role") == "ADMIN" and data.get("isVerified") == 1)
        return data

    def get_by_user_id(self, user_id: int, conn=None) -> dict | None:
        row = self.fetch_one(
            f"{_ADMIN_SELECT_SQL} WHERE wa.userID = ?",
            (user_id,),
            conn=conn,
        )
        return self._hydrate_admin(row)

    def get_by_id(self, admin_id: int, conn=None) -> dict | None:
        row = self.fetch_one(
            f"{_ADMIN_SELECT_SQL} WHERE wa.adminID = ?",
            (admin_id,),
            conn=conn,
        )
        return self._hydrate_admin(row)

    def list_all(self) -> list[dict]:
        rows = self.fetch_all(f"{_ADMIN_SELECT_SQL} ORDER BY wa.adminID ASC")
        return [self._hydrate_admin(row) for row in rows]

    def count_active(self, conn=None) -> int:
        row = self.fetch_one(
            """
            SELECT COUNT(*) AS cnt
            FROM WebsiteAdmin wa
            JOIN User u ON u.userID = wa.userID
            WHERE u.role = 'ADMIN' AND u.isVerified = 1
            """,
            conn=conn,
        )
        return int(row["cnt"]) if row else 0

    def is_last_active_admin(self, admin_id: int, conn=None) -> bool:
        target = self.get_by_id(admin_id, conn=conn)
        if not target or not target["isActive"]:
            return False
        return self.count_active(conn=conn) <= 1

    def deactivate_admin(
        self,
        target_admin_id: int,
        acting_admin_user_id: int,
        ip_address: str | None = None,
    ) -> dict:
        with self.transaction() as conn:
            target = self.get_by_id(target_admin_id, conn=conn)
            if target is None:
                raise NotFoundError("Administrator not found.")
            if not target["isActive"]:
                raise RepositoryError("Administrator is already deactivated.")

            if self.is_last_active_admin(target_admin_id, conn=conn):
                raise InvariantViolationError(
                    "Invariant Violation: Minimum 1 Administrator Required"
                )

            self.execute(
                "UPDATE User SET isVerified = 0 WHERE userID = ?",
                (target["userID"],),
                conn=conn,
            )
            self._audit_repo.insert_entry(
                user_id=acting_admin_user_id,
                action_type="ADMIN_DEACTIVATED",
                target_entity=f"WebsiteAdmin:{target_admin_id}",
                details=f"Deactivated admin {target['email']}",
                ip_address=ip_address[:45] if isinstance(ip_address, str) else None,
                conn=conn,
            )
            return self.get_by_id(target_admin_id, conn=conn)

    def create_admin(
        self,
        email: str,
        password_hash: str,
        admin_staff_email: str,
        department_office: str | None,
        permissions_level: str,
        acting_admin_user_id: int,
        ip_address: str | None = None,
    ) -> dict:
        try:
            with self.transaction() as conn:
                acting = self.get_by_user_id(acting_admin_user_id, conn=conn)
                if (
                    not acting
                    or not acting["isActive"]
                    or acting["permissionsLevel"] != "SUPER_ADMIN"
                ):
                    raise PermissionError(
                        "Only an active SUPER_ADMIN can create administrators."
                    )

                new_user_id = self.execute(
                    "INSERT INTO User (email, passwordHash, role, isVerified) VALUES (?, ?, 'ADMIN', 1)",
                    (email, password_hash),
                    conn=conn,
                )
                new_admin_id = self.execute(
                    """
                    INSERT INTO WebsiteAdmin (userID, adminStaffEmail, departmentOffice, permissionsLevel)
                    VALUES (?, ?, ?, ?)
                    """,
                    (new_user_id, admin_staff_email, department_office, permissions_level),
                    conn=conn,
                )
                self._audit_repo.insert_entry(
                    user_id=acting_admin_user_id,
                    action_type="ADMIN_CREATED",
                    target_entity=f"WebsiteAdmin:{new_admin_id}",
                    details=f"Created {permissions_level} admin ({email})",
                    ip_address=ip_address[:45] if isinstance(ip_address, str) else None,
                    conn=conn,
                )
                return self.get_by_id(new_admin_id, conn=conn)
        except (sqlite3.IntegrityError, DatabaseError) as exc:
            integrity = _is_integrity_error(exc)
            if integrity is not None:
                raise ConflictError("An administrator with that email already exists.") from exc
            raise


class PasswordResetTokenRepository(BaseRepository):
    """Persistence repository for single-use password reset tokens."""

    @property
    def table_name(self) -> str:
        return "PasswordResetToken"

    def create_token(self, user_id: int, token_hash: str, expires_at: str) -> int:
        return self.execute(
            """
            INSERT INTO PasswordResetToken (user_id, tokenHash, expiresAt, isUsed)
            VALUES (?, ?, ?, 0)
            """,
            (user_id, token_hash, expires_at),
        )

    def find_by_hash(self, token_hash: str, conn=None) -> dict | None:
        return self.fetch_one(
            "SELECT * FROM PasswordResetToken WHERE tokenHash = ?",
            (token_hash,),
            conn=conn,
        )

    def find_valid_by_hash(self, token_hash: str, now_iso: str | None = None, conn=None) -> dict | None:
        now = now_iso or datetime.now(timezone.utc).isoformat()
        return self.fetch_one(
            """
            SELECT * FROM PasswordResetToken
            WHERE tokenHash = ? AND isUsed = 0 AND expiresAt >= ?
            """,
            (token_hash, now),
            conn=conn,
        )

    def mark_used(self, token_id: int | None, user_id: int) -> None:
        self.execute(
            """
            UPDATE PasswordResetToken
            SET isUsed = 1
            WHERE tokenID = ? OR (user_id = ? AND isUsed = 0)
            """,
            (token_id, user_id),
        )

    def purge_expired(self, now_iso: str | None = None) -> int:
        now = now_iso or datetime.now(timezone.utc).isoformat()
        return self.execute(
            "DELETE FROM PasswordResetToken WHERE isUsed = 1 OR expiresAt < ?",
            (now,),
        )


__all__ = [
    "AuditLogRepository",
    "PasswordResetTokenRepository",
    "StudentRepository",
    "UserRepository",
    "WebsiteAdminRepository",
]
