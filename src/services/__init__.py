"""Zewail Pulse — Infrastructure Services Package."""

__all__ = []

try:
    from src.services.email_service import EmailService

    __all__.append("EmailService")
except ImportError:
    EmailService = None
