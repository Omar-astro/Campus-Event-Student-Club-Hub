# ============================================================================
# Zewail Pulse — Models Package Marker (MVC Model Layer)
# Reference: SDD Section 4.1.2 & Figure 4.2
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-13] Phase 4 Domain Model Package Exports
# What needs to be built here:
# - Export Phase 4 Model classes: User, Student, PasswordResetToken, AuditLog,
#   Venue, Event, EventRegistration, Bookmark, Club, Membership.
# - Enforce MVC boundary: ONLY classes in src/models/ may execute sqlite3 SQL;
#   Models must never import Flask request/session/HTML objects.

from src.models.user import User
from src.models.student import Student
from src.models.password_reset_token import PasswordResetToken
from src.models.audit_log import AuditLog

try:
    from src.models.venue import Venue
except ImportError:
    Venue = None

try:
    from src.models.event import Event
except ImportError:
    Event = None

try:
    from src.models.event_registration import EventRegistration
except ImportError:
    EventRegistration = None

try:
    from src.models.bookmark import Bookmark
except ImportError:
    Bookmark = None

try:
    from src.models.club import Club
except ImportError:
    Club = None

try:
    from src.models.membership import Membership
except ImportError:
    Membership = None
