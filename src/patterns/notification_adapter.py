"""Bonus 1D (B1D-02): Adapter Pattern for Outbound Notifications."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from email.message import EmailMessage
import logging
import smtplib
from typing import Any

logger = logging.getLogger(__name__)


class NotificationAdapter(ABC):
    """Target Adapter interface decoupling services from outbound mail transports."""

    @abstractmethod
    def send(self, to_email: str, subject: str, body: str) -> dict:
        """Send or record an email notification and return delivery metadata."""


class SMTPNotificationAdapter(NotificationAdapter):
    """Concrete Adapter delivering emails over SMTP with optional STARTTLS."""

    def __init__(
        self,
        host: str = "smtp.gmail.com",
        port: int = 587,
        use_tls: bool = True,
        user: str = "",
        password: str = "",
        timeout: int = 10,
    ) -> None:
        self.host = host
        self.port = int(port)
        self.use_tls = bool(use_tls)
        self.user = user
        self.password = password
        self.timeout = timeout

    def send(self, to_email: str, subject: str, body: str) -> dict:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.user or "noreply@zewailcity.edu.eg"
        msg["To"] = to_email
        msg.set_content(body)

        with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as server:
            server.ehlo()
            if self.use_tls:
                server.starttls()
                server.ehlo()
            server.login(self.user, self.password)
            server.send_message(msg)

        return {
            "status": "sent",
            "to": to_email,
            "subject": subject,
        }


class MockNotificationAdapter(NotificationAdapter):
    """Concrete Adapter recording notifications in-memory for tests and offline dev."""

    def __init__(self, sender_address: str = "noreply@zewailcity.edu.eg") -> None:
        self.sender_address = sender_address
        self.outbox: list[dict[str, str]] = []

    def clear(self) -> None:
        self.outbox.clear()

    def send(self, to_email: str, subject: str, body: str) -> dict:
        logger.info("[Mock Email] To: %s | Subject: %s", to_email, subject)
        record = {
            "status": "mocked",
            "to": to_email,
            "from": self.sender_address,
            "subject": subject,
            "body": body,
        }
        self.outbox.append(record)
        return {
            "status": "mocked",
            "to": to_email,
            "subject": subject,
            "body": body,
        }


def _read_setting(config: Any, key: str, default: Any = None) -> Any:
    if isinstance(config, Mapping):
        return config.get(key, default)
    return getattr(config, key, default)


def build_notification_adapter(config: Any) -> NotificationAdapter:
    """Select MockNotificationAdapter or SMTPNotificationAdapter based on app settings."""
    host = _read_setting(config, "SMTP_HOST", "smtp.gmail.com")
    port = int(_read_setting(config, "SMTP_PORT", 587))
    use_tls = bool(_read_setting(config, "SMTP_USE_TLS", True))
    user = _read_setting(config, "SMTP_USER", "")
    password = _read_setting(config, "SMTP_PASSWORD", "")
    testing = bool(_read_setting(config, "TESTING", False))

    if testing or not host or not user or not password:
        return MockNotificationAdapter(sender_address=user or "noreply@zewailcity.edu.eg")

    return SMTPNotificationAdapter(
        host=host,
        port=port,
        use_tls=use_tls,
        user=user,
        password=password,
    )


__all__ = [
    "NotificationAdapter",
    "SMTPNotificationAdapter",
    "MockNotificationAdapter",
    "build_notification_adapter",
]
