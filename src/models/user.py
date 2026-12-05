# ============================================================================
# Zewail Pulse — User Domain Model Template (FR-01, FR-02)
# Reference: SDD Figure 4.2, Figure 4.4 & Section 4.4.3 (Table: User)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-14] User Attributes, Domain Validation, Argon2id Hashing & Creation
# What needs to be built here:
# - Define class User with attributes: userID, email, passwordHash, role ('STUDENT'/'ADMIN'),
#   failedAttempts, lockedUntil, isVerified, createdAt.
# - validate_email(email): strictly enforce lowercase @zewailcity.edu.eg domain syntax.
# - validate_password_complexity(raw_password): minimum 8 chars, >= 1 uppercase, >= 1 digit, >= 1 special symbol.
# - hash_password(raw_password): hash exclusively with Argon2id (argon2-cffi PasswordHasher) and unique salt;
#   never log or store plaintext passwords (SRS Constraint 4 & 5).
# - findByEmail(email) and create_student_user(...) inside write_transaction creating User (isVerified=1)
#   and linked Student row atomically, raising clear domain errors on duplicate email or studentID.

import re
import sqlite3
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from src.db import DatabaseError, get_db_connection, write_transaction

_EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@zewailcity\.edu\.eg$")
_STUDENT_ID_RE = re.compile(r"^202\d{6}$")
_PASSWORD_HASHER = PasswordHasher()


class UserDomainError(ValueError):
    pass


class User:
    def __init__(
        self,
        userID=None,
        email=None,
        passwordHash=None,
        role="STUDENT",
        failedAttempts=0,
        lockedUntil=None,
        isVerified=1,
        createdAt=None,
    ):
        self.userID = userID
        self.email = email
        self.passwordHash = passwordHash
        self.role = role
        self.failedAttempts = failedAttempts
        self.lockedUntil = lockedUntil
        self.isVerified = isVerified
        self.createdAt = createdAt

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(**dict(row))

    @staticmethod
    def validate_email(email):
        if not isinstance(email, str):
            raise UserDomainError("Email must be a string.")
        cleaned = email.strip()
        if cleaned != cleaned.lower():
            raise UserDomainError("Email must be lowercase.")
        if len(cleaned) > 100 or not _EMAIL_RE.match(cleaned):
            raise UserDomainError("Email must be a valid @zewailcity.edu.eg address.")
        return cleaned

    @staticmethod
    def validate_password_complexity(raw_password):
        if not isinstance(raw_password, str) or len(raw_password) < 8:
            raise UserDomainError("Password must be at least 8 characters long.")
        if not any(ch.isupper() for ch in raw_password):
            raise UserDomainError("Password must contain at least 1 uppercase letter.")
        if not any(ch.isdigit() for ch in raw_password):
            raise UserDomainError("Password must contain at least 1 digit.")
        if not any(not ch.isalnum() for ch in raw_password):
            raise UserDomainError("Password must contain at least 1 special symbol.")

    @staticmethod
    def hash_password(raw_password):
        User.validate_password_complexity(raw_password)
        return _PASSWORD_HASHER.hash(raw_password)

    @classmethod
    def findByEmail(cls, email):
        if not isinstance(email, str) or not email.strip():
            return None
        cleaned = email.strip().lower()
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM User WHERE email = ?",
                (cleaned,),
            ).fetchone()
            return cls.from_row(row)
        finally:
            conn.close()

    @classmethod
    def findById(cls, user_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM User WHERE userID = ?",
                (user_id,),
            ).fetchone()
            return cls.from_row(row)
        finally:
            conn.close()

    @classmethod
    def create_student_user(
        cls,
        email,
        raw_password,
        studentID,
        fullName,
        phoneNumber=None,
        major=None,
        cohortYear=None,
        bio=None,
        profilePicture=None,
    ):
        clean_email = cls.validate_email(email)
        if not isinstance(studentID, str) or not _STUDENT_ID_RE.match(studentID.strip()):
            raise UserDomainError("Student ID must be 9 digits starting with 202.")
        clean_student_id = studentID.strip()

        if not isinstance(fullName, str) or not fullName.strip() or len(fullName.strip()) > 100:
            raise UserDomainError("Full name is required and must be at most 100 characters.")
        clean_name = fullName.strip()

        password_hash = cls.hash_password(raw_password)

        try:
            with write_transaction() as conn:
                cursor = conn.execute(
                    "INSERT INTO User (email, passwordHash, role, isVerified) VALUES (?, ?, 'STUDENT', 1)",
                    (clean_email, password_hash),
                )
                user_id = cursor.lastrowid
                conn.execute(
                    """
                    INSERT INTO Student (
                        studentID, userID, fullName, phoneNumber,
                        major, cohortYear, bio, profilePicture
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        clean_student_id,
                        user_id,
                        clean_name,
                        phoneNumber,
                        major,
                        cohortYear,
                        bio,
                        profilePicture,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM User WHERE userID = ?",
                    (user_id,),
                ).fetchone()
                return cls.from_row(row)
        except (sqlite3.IntegrityError, DatabaseError) as exc:
            cause = exc.__cause__ if isinstance(exc, DatabaseError) else exc
            if isinstance(cause, sqlite3.IntegrityError):
                msg = str(cause).lower()
                if "user.email" in msg or "email" in msg:
                    raise UserDomainError("Email is already registered.") from exc
                if "student.studentid" in msg or "studentid" in msg:
                    raise UserDomainError("Student ID is already registered.") from exc
                raise UserDomainError("Account already exists.") from exc
            raise
            raise UserDomainError("Could not create student user due to a constraint error.") from exc

    # [PH-15] User Authentication & Brute-Force Lockout Logic (FR-02, NFR-2)
    # What needs to be built here:
    # - verifyPassword(raw_password): verify password against stored Argon2id passwordHash.
    # - isLocked(): check if lockedUntil is set and current UTC time < lockedUntil; return boolean + remaining seconds.
    # - registerFailure(ip_address): increment failedAttempts; if failedAttempts >= 5 within 15 minutes,
    #   set lockedUntil = now + 15 minutes and trigger AuditLog.record(..., actionType='LOCKOUT', ...).
    # - resetFailedAttempts(): reset failedAttempts=0 and lockedUntil=NULL on successful login.
    # - updatePassword(new_raw_password): re-hash via Argon2id and persist updated passwordHash.

    def verifyPassword(self, raw_password):
        if not isinstance(raw_password, str) or not self.passwordHash:
            return False
        try:
            return _PASSWORD_HASHER.verify(self.passwordHash, raw_password)
        except VerificationError:
            return False

    def isLocked(self):
        if not self.lockedUntil:
            return False, 0
        locked_dt = datetime.fromisoformat(str(self.lockedUntil).replace("Z", "+00:00"))
        if locked_dt.tzinfo is None:
            locked_dt = locked_dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        if now < locked_dt:
            remaining = max(1, int((locked_dt - now).total_seconds()))
            return True, remaining
        return False, 0

    def registerFailure(self, ip_address=None):
        self.failedAttempts = (self.failedAttempts or 0) + 1
        if self.failedAttempts >= 5:
            self.lockedUntil = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()

        with write_transaction() as conn:
            conn.execute(
                "UPDATE User SET failedAttempts = ?, lockedUntil = ? WHERE userID = ?",
                (self.failedAttempts, self.lockedUntil, self.userID),
            )
            if self.failedAttempts >= 5:
                try:
                    from src.models.audit_log import AuditLog

                    AuditLog.record(
                        user_id=self.userID,
                        action_type="LOCKOUT",
                        target_entity=f"User:{self.userID}",
                        details="Account locked for 15 minutes after 5 failed login attempts.",
                        ip_address=ip_address,
                        conn=conn,
                    )
                except ImportError:
                    pass

    def resetFailedAttempts(self):
        self.failedAttempts = 0
        self.lockedUntil = None
        with write_transaction() as conn:
            conn.execute(
                "UPDATE User SET failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
                (self.userID,),
            )

    def updatePassword(self, new_raw_password):
        new_hash = self.hash_password(new_raw_password)
        self.passwordHash = new_hash
        with write_transaction() as conn:
            conn.execute(
                "UPDATE User SET passwordHash = ? WHERE userID = ?",
                (new_hash, self.userID),
            )

