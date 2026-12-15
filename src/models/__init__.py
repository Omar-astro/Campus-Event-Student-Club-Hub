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
