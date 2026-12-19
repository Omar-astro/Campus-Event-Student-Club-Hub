"""Bonus 1C: Repository Package Exports (Identity implemented; Event/Club ready for teammates)."""

from src.repositories.base_repository import (
    BaseRepository,
    ConflictError,
    DatabaseError,
    InvariantViolationError,
    NotFoundError,
    RepositoryError,
)
from src.repositories.identity_repository import (
    AuditLogRepository,
    PasswordResetTokenRepository,
    StudentRepository,
    UserRepository,
    WebsiteAdminRepository,
)

__all__ = [
    "BaseRepository",
    "RepositoryError",
    "NotFoundError",
    "ConflictError",
    "InvariantViolationError",
    "DatabaseError",
    "UserRepository",
    "StudentRepository",
    "WebsiteAdminRepository",
    "PasswordResetTokenRepository",
    "AuditLogRepository",
]

for _optional_module in ("src.repositories.event_repository", "src.repositories.club_repository"):
    try:
        _mod = __import__(_optional_module, fromlist=["__all__"])
        for _name in getattr(_mod, "__all__", []):
            globals()[_name] = getattr(_mod, _name)
            __all__.append(_name)
    except ImportError:
        pass
