"""
=========================================================================
[P5-29] Model: WebsiteAdmin (FR-20 — Platform Governance & Min-1 Admin Guard)
Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
=========================================================================
"""

import sqlite3

from src.db import DatabaseError, get_db_connection, write_transaction
from src.models.audit_log import AuditLog
from src.models.user import User, UserDomainError

VALID_PERMISSION_LEVELS = ("SUPER_ADMIN", "EVENT_MODERATOR")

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


class WebsiteAdminError(Exception):
    """Domain error for WebsiteAdmin operations with an HTTP status code."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class InvariantViolationError(WebsiteAdminError):
    """Raised when a platform safety invariant (e.g., Min-1 Admin) would break."""

    def __init__(self, message="Invariant Violation: Minimum 1 Administrator Required"):
        super().__init__(message, status_code=409)


def _row_to_admin_dict(row):
    if row is None:
        return None
    data = dict(row)
    data["isActive"] = bool(data.get("role") == "ADMIN" and data.get("isVerified") == 1)
    return data


def _with_conn(conn, fn):
    if conn is not None:
        return fn(conn)
    own_conn = get_db_connection()
    try:
        return fn(own_conn)
    finally:
        own_conn.close()


class WebsiteAdmin:
    """Data-access and Min-1 Admin invariant guards for platform administrators (FR-20)."""

    @staticmethod
    def getByUserId(user_id, conn=None):
        return _with_conn(
            conn,
            lambda c: _row_to_admin_dict(
                c.execute(f"{_ADMIN_SELECT_SQL} WHERE wa.userID = ?", (user_id,)).fetchone()
            ),
        )

    @staticmethod
    def getById(admin_id, conn=None):
        return _with_conn(
            conn,
            lambda c: _row_to_admin_dict(
                c.execute(f"{_ADMIN_SELECT_SQL} WHERE wa.adminID = ?", (admin_id,)).fetchone()
            ),
        )

    @staticmethod
    def listAll():
        return _with_conn(
            None,
            lambda c: [
                _row_to_admin_dict(row)
                for row in c.execute(f"{_ADMIN_SELECT_SQL} ORDER BY wa.adminID ASC").fetchall()
            ],
        )

    @staticmethod
    def countActiveAdmins(conn=None):
        sql = """
            SELECT COUNT(*) AS cnt
            FROM WebsiteAdmin wa
            JOIN User u ON u.userID = wa.userID
            WHERE u.role = 'ADMIN' AND u.isVerified = 1
        """
        return _with_conn(conn, lambda c: c.execute(sql).fetchone()["cnt"])

    @classmethod
    def isLastActiveAdmin(cls, admin_id, conn=None):
        def _check(c):
            target = cls.getById(admin_id, conn=c)
            if not target or not target["isActive"]:
                return False
            return cls.countActiveAdmins(conn=c) <= 1

        return _with_conn(conn, _check)

    @classmethod
    def deactivate(cls, target_admin_id, acting_admin_user_id, ip_address=None):
        """Deactivate an admin account inside a transaction, enforcing the Min-1 Admin invariant."""
        with write_transaction() as conn:
            target = cls.getById(target_admin_id, conn=conn)
            if target is None:
                raise WebsiteAdminError("Administrator not found.", 404)
            if not target["isActive"]:
                raise WebsiteAdminError("Administrator is already deactivated.", 400)

            if cls.isLastActiveAdmin(target_admin_id, conn=conn):
                raise InvariantViolationError("Invariant Violation: Minimum 1 Administrator Required")

            conn.execute("UPDATE User SET isVerified = 0 WHERE userID = ?", (target["userID"],))
            AuditLog.record(
                user_id=acting_admin_user_id,
                action_type="ADMIN_DEACTIVATED",
                target_entity=f"WebsiteAdmin:{target_admin_id}",
                details=f"Deactivated admin {target['email']}",
                ip_address=ip_address,
                conn=conn,
            )
            return cls.getById(target_admin_id, conn=conn)

    @classmethod
    def createAdmin(
        cls,
        email,
        password,
        admin_staff_email,
        department_office,
        permissions_level,
        acting_admin_user_id,
        ip_address=None,
    ):
        """Create a new WebsiteAdmin + User(role='ADMIN'); only callable by an active SUPER_ADMIN."""
        try:
            clean_email = User.validate_email(email)
            password_hash = User.hash_password(password)
        except UserDomainError as exc:
            raise WebsiteAdminError(str(exc), 400) from exc

        if not isinstance(admin_staff_email, str) or "@" not in admin_staff_email.strip() or len(admin_staff_email.strip()) > 100:
            raise WebsiteAdminError("Valid admin staff email (<= 100 chars) is required.", 400)
        clean_staff_email = admin_staff_email.strip().lower()

        clean_office = department_office.strip() if isinstance(department_office, str) and department_office.strip() else None
        if clean_office is not None and len(clean_office) > 80:
            raise WebsiteAdminError("Department office must be at most 80 characters.", 400)

        if permissions_level not in VALID_PERMISSION_LEVELS:
            raise WebsiteAdminError("permissionsLevel must be SUPER_ADMIN or EVENT_MODERATOR.", 400)

        try:
            with write_transaction() as conn:
                acting = cls.getByUserId(acting_admin_user_id, conn=conn)
                if not acting or not acting["isActive"] or acting["permissionsLevel"] != "SUPER_ADMIN":
                    raise WebsiteAdminError("Only an active SUPER_ADMIN can create administrators.", 403)

                user_cursor = conn.execute(
                    "INSERT INTO User (email, passwordHash, role, isVerified) VALUES (?, ?, 'ADMIN', 1)",
                    (clean_email, password_hash),
                )
                new_user_id = user_cursor.lastrowid

                admin_cursor = conn.execute(
                    """
                    INSERT INTO WebsiteAdmin (userID, adminStaffEmail, departmentOffice, permissionsLevel)
                    VALUES (?, ?, ?, ?)
                    """,
                    (new_user_id, clean_staff_email, clean_office, permissions_level),
                )
                new_admin_id = admin_cursor.lastrowid

                AuditLog.record(
                    user_id=acting_admin_user_id,
                    action_type="ADMIN_CREATED",
                    target_entity=f"WebsiteAdmin:{new_admin_id}",
                    details=f"Created {permissions_level} admin ({clean_email})",
                    ip_address=ip_address,
                    conn=conn,
                )
                return cls.getById(new_admin_id, conn=conn)
        except (sqlite3.IntegrityError, DatabaseError) as exc:
            cause = exc.__cause__ if isinstance(exc, DatabaseError) else exc
            if isinstance(cause, sqlite3.IntegrityError):
                raise WebsiteAdminError("An administrator with that email already exists.", 409) from exc
            raise
