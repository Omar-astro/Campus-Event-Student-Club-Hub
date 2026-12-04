# ============================================================================
# Zewail Pulse — Bookmark Domain Model Template (FR-08)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: Bookmark)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-47] Event Bookmark Toggle & Reminder Deduplication Flag
# What needs to be built here:
# - Define class Bookmark with attributes: bookmarkID, student_id, event_id, reminderSent, createdAt.
# - toggle(student_id, event_id): if bookmark exists, delete row and return bookmarked=False;
#   otherwise insert new row (reminderSent=0, createdAt=UTC now) and return bookmarked=True.
# - listByStudent(student_id): return bookmarked Event records for student dashboard.
# - getPendingReminderTargets(event_id): return student emails where bookmark.event_id == event_id and reminderSent == 0.
# - markReminderSent(event_id): update reminderSent = 1 for event_id after 24h reminder dispatch to prevent duplicates.
