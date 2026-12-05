# ============================================================================
# Zewail Pulse — Backend Services Package Marker
# Note: Code removed — placeholder comment only.
# ============================================================================

# [PH-20] Services Package Initialization
# What needs to be built here:
# - Mark src/services/ as a Python package containing infrastructure services
#   (email_service.py for SMTP STARTTLS and scheduler.py for 24h background reminders).

"""Zewail Pulse — Infrastructure Services Package."""

__all__ = []

try:
    from src.services.email_service import EmailService

    __all__.append("EmailService")
except ImportError:
    EmailService = None
