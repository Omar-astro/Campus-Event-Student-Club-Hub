from datetime import datetime, timezone
from src.models.event import EventNotFoundError
from src.repositories.event_repository import BookmarkRepository

_bookmarks = BookmarkRepository()


class Bookmark:
    def __init__(
        self,
        bookmarkID=None,
        student_id=None,
        event_id=None,
        reminderSent=0,
        createdAt=None
    ):
        self.bookmarkID = bookmarkID
        self.student_id = student_id
        self.event_id = event_id
        self.reminderSent = reminderSent
        self.createdAt = createdAt

    @staticmethod
    def toggle(student_id, event_id):
        """Toggle a student's bookmark on an approved event."""
        state = _bookmarks.toggle(student_id, event_id)
        if state is None:
            raise EventNotFoundError("Event not found")
        return {"bookmarked": state}

    @staticmethod
    def isBookmarked(student_id, event_id):
        """Return True if the student currently bookmarks the given event."""
        return _bookmarks.exists(student_id, event_id)

    @staticmethod
    def listByStudent(student_id):
        """List all events bookmarked by a student in chronological order."""
        return _bookmarks.list_by_student(student_id)

    @staticmethod
    def getPendingReminderTargets(event_id):
        """Return distinct emails of bookmarkers who have not yet received a 24h reminder."""
        return _bookmarks.list_pending_reminder_targets(event_id)

    @staticmethod
    def markReminderSent(event_id):
        """Mark all bookmarks for an event as having received the 24h reminder."""
        return _bookmarks.mark_reminder_sent(event_id)

    @staticmethod
    def markReminderSentForRecipient(event_id, email):
        return _bookmarks.mark_reminder_sent(event_id, email or "")