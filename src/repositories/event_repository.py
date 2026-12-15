"""
=========================================================================
[B1C-03] BONUS 1C (+1.0 Grade): Event, Venue & Proposal Repositories
Owner: Abdelrahman Rabee (202400911) | Dedicated Branch: bonus/repository-pattern
=========================================================================
What needs to be built here:
Extract all SQL queries from event/venue/proposal models into repositories extending BaseRepository:
1. VenueRepository: get_by_id, list_all, find_overlapping_bookings (events + pending proposals).
2. EventRepository: list_filtered, get_detail_with_capacity, count_active_registrations,
   create_from_proposal, create_official, mark_cancelled, list_due_for_reminder.
3. EventRegistrationRepository: get_student_registration, create_atomic_registration, cancel,
   list_roster, update_attendance, list_registered_emails.
4. BookmarkRepository: toggle, list_by_student, list_pending_reminder_targets, mark_reminder_sent.
5. EventProposalRepository: insert_with_hold, withdraw, list_by_club, list_by_status,
   approve_and_commit_event, reject_with_feedback.
=========================================================================
"""
