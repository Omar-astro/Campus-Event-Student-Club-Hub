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

try:
    from src.models.announcement import Announcement
except ImportError:
    Announcement = None

try:
    from src.models.budget_entry import BudgetEntry
except ImportError:
    BudgetEntry = None

try:
    from src.models.question_answer import QuestionAnswer
except ImportError:
    QuestionAnswer = None

try:
    from src.models.event_proposal import EventProposal
except ImportError:
    EventProposal = None

try:
    from src.models.club_charter_request import ClubCharterRequest
except ImportError:
    ClubCharterRequest = None

try:
    from src.models.website_admin import WebsiteAdmin
except ImportError:
    WebsiteAdmin = None

__all__ = [
    "User",
    "Student",
    "PasswordResetToken",
    "AuditLog",
    "Venue",
    "Event",
    "EventRegistration",
    "Bookmark",
    "Club",
    "Membership",
    "Announcement",
    "BudgetEntry",
    "QuestionAnswer",
    "EventProposal",
    "ClubCharterRequest",
    "WebsiteAdmin",
]

# =========================================================================
# [B2-02] Optional Bonus 2 Exports (on branch bonus/req-evolution):
# - EventWaitlist      (src/models/event_waitlist.py)       [FR-21]
# - EventFeedback      (src/models/event_feedback.py)       [FR-22]
# =========================================================================