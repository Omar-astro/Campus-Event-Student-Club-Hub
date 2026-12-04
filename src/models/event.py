# ============================================================================
# Zewail Pulse — Event Domain Model Template (FR-05, FR-06, FR-08)
# Reference: SDD Figure 4.2, Figure 4.3 & Section 4.4.3 (Table: Event)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-43] Event Discovery Queries, Multi-Tag Filtering & Showcase Details (FR-05, FR-06)
# What needs to be built here:
# - Define class Event with attributes: eventID, club_id (nullable), venue_id, title, description,
#   category, majorFocus, eventDate, startTime, endTime, capacity, posterImage, approvalStatus.
# - listEvents(search=None, category=None, major=None, date_from=None, date_to=None, only_open=False):
#   query APPROVED events joined with Venue and Club (LEFT JOIN Club so club_id=NULL maps hostName to
#   "University Administration" per FR-06 Scenario 6.3), dynamically computing registeredCount and availableSeats.
# - getById(event_id): return full event metadata, venue seatingCapacity, host info, and derived capacity status.

# [PH-44] Derived Capacity Calculation & 24-Hour Reminder Target Query (FR-06, FR-08)
# What needs to be built here:
# - getAvailableCapacity(event_id, conn=None): compute Event.capacity - COUNT(EventRegistration WHERE status='REGISTERED').
#   Never store registeredCount in DB; always verify capacity <= Venue.seatingCapacity.
# - isFull(event_id, conn=None): return True when getAvailableCapacity(event_id) <= 0.
# - getEventsDueForReminder(window_start, window_end): select APPROVED events whose start timestamp falls
#   within the 24-hour reminder window so EventController.sendDueReminders() can notify attendees & bookmarkers.
