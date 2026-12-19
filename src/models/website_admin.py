"""
=========================================================================
[P5-29] Model: WebsiteAdmin (FR-20 — Platform Governance & Min-1 Admin Guard)
Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
Refactored for Bonus 1C (B1C-02) to delegate persistence to WebsiteAdminRepository.
=========================================================================
"""

from src.models.user import User, UserDomainError
from src.repositories.base_repository import (
    ConflictError,
    InvariantViolationError as RepoInvariantViolationError,
    NotFoundError,
    RepositoryError,
)
from src.repositories.identity_repository import WebsiteAdminRepository

VALID_PERMISSION_LEVELS = ("SUPER_ADMIN", "EVENT_MODERATOR")

_admin_repo = WebsiteAdminRepository()


class WebsiteAdminError(Exception):
    """Domain error for WebsiteAdmin operations with an HTTP status code."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


class InvariantViolationError(WebsiteAdminError):
    """Raised when a platform safety invariant (e.g., Min-1 Admin) would break."""

    def __init__(self, message="Invariant Violation: Minimum 1 Administrator Required"):
        super().__init__(message, status_code=409)


class WebsiteAdmin:
    """Data-access and Min-1 Admin invariant guards for platform administrators (FR-20)."""

    @staticmethod
    def getByUserId(user_id, conn=None):
        return _admin_repo.get_by_user_id(user_id, conn=conn)

    @staticmethod
    def getById(admin_id, conn=None):
        return _admin_repo.get_by_id(admin_id, conn=conn)

    @staticmethod
    def listAll():
        return _admin_repo.list_all()

    @staticmethod
    def countActiveAdmins(conn=None):
        return _admin_repo.count_active(conn=conn)

    @classmethod
    def isLastActiveAdmin(cls, admin_id, conn=None):
        return _admin_repo.is_last_active_admin(admin_id, conn=conn)

    @classmethod
    def deactivate(cls, target_admin_id, acting_admin_user_id, ip_address=None):
        """Deactivate an admin account inside a transaction, enforcing the Min-1 Admin invariant."""
        try:
            return _admin_repo.deactivate_admin(
                target_admin_id=target_admin_id,
                acting_admin_user_id=acting_admin_user_id,
                ip_address=ip_address,
            )
        except NotFoundError as exc:
            raise WebsiteAdminError(str(exc), 404) from exc
        except RepoInvariantViolationError as exc:
            raise InvariantViolationError(str(exc)) from exc
        except RepositoryError as exc:
            raise WebsiteAdminError(str(exc), 400) from exc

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
            return _admin_repo.create_admin(
                email=clean_email,
                password_hash=password_hash,
                admin_staff_email=clean_staff_email,
                department_office=clean_office,
                permissions_level=permissions_level,
                acting_admin_user_id=acting_admin_user_id,
                ip_address=ip_address,
            )
        except PermissionError as exc:
            raise WebsiteAdminError(str(exc), 403) from exc
        except ConflictError as exc:
            raise WebsiteAdminError(str(exc), 409) from exc
