"""Bonus 1D: Design Patterns Package Exports (Singleton, Adapter, Strategy)."""

from src.patterns.db_manager import DatabaseManager
from src.patterns.notification_adapter import (
    MockNotificationAdapter,
    NotificationAdapter,
    SMTPNotificationAdapter,
    build_notification_adapter,
)

__all__ = [
    "DatabaseManager",
    "NotificationAdapter",
    "SMTPNotificationAdapter",
    "MockNotificationAdapter",
    "build_notification_adapter",
]

try:
    from src.patterns import strategies as _strategies

    for _name in getattr(_strategies, "__all__", []):
        globals()[_name] = getattr(_strategies, _name)
        __all__.append(_name)
except ImportError:
    pass
