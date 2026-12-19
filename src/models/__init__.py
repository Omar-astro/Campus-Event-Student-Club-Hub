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

# =========================================================================
# [P5-04a] Phase 5 Model Exports (All 16 SDD Domain Models)
# Register once implemented:
# - Announcement       (src/models/announcement.py)         [FR-13]
# - BudgetEntry        (src/models/budget_entry.py)         [FR-13]
# - QuestionAnswer     (src/models/question_answer.py)      [FR-14, FR-20]
# - EventProposal      (src/models/event_proposal.py)       [FR-16, FR-17]
# - ClubCharterRequest (src/models/club_charter_request.py) [FR-18, FR-19]
# - WebsiteAdmin       (src/models/website_admin.py)        [FR-20]
#
# [B2-02] Optional Bonus 2 Exports (on branch bonus/req-evolution):
# - EventWaitlist      (src/models/event_waitlist.py)       [FR-21]
# - EventFeedback      (src/models/event_feedback.py)       [FR-22]
# =========================================================================

