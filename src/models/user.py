import re
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError

from src.repositories.base_repository import ConflictError
from src.repositories.identity_repository import UserRepository

_EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@zewailcity\.edu\.eg$")
_STUDENT_ID_RE = re.compile(r"^202\d{6}$")
_PASSWORD_HASHER = PasswordHasher()
_user_repo = UserRepository()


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
        return cls.from_row(_user_repo.find_by_email(cleaned))

    @classmethod
    def findById(cls, user_id):
        return cls.from_row(_user_repo.find_by_id(user_id))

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
            row = _user_repo.create_student_with_user(
                email=clean_email,
                password_hash=password_hash,
                student_id=clean_student_id,
                full_name=clean_name,
                phone_number=phoneNumber,
                major=major,
                cohort_year=cohortYear,
                bio=bio,
                profile_picture=profilePicture,
            )
            return cls.from_row(row)
        except ConflictError as exc:
            raise UserDomainError(str(exc)) from exc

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

        _user_repo.increment_failed_attempts(
            user_id=self.userID,
            failed_attempts=self.failedAttempts,
            locked_until=self.lockedUntil,
            record_lockout_audit=(self.failedAttempts >= 5),
            ip_address=ip_address,
        )

    def resetFailedAttempts(self):
        self.failedAttempts = 0
        self.lockedUntil = None
        _user_repo.reset_failed_attempts(self.userID)

    def updatePassword(self, new_raw_password):
        new_hash = self.hash_password(new_raw_password)
        self.passwordHash = new_hash
        _user_repo.update_password(self.userID, new_hash)

