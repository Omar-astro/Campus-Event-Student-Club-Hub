"""
=========================================================================
[B1C-01a] BONUS 1C (+1.0 Grade): Repository Layer Package Marker
Owner: Team 17 (Shared) | Dedicated Branch: bonus/repository-pattern
=========================================================================
IMPORTANT: Develop and commit this ONLY on dedicated branch `bonus/repository-pattern`!
(Skippable independently if Bonus 1C is not claimed.)

Purpose:
- Isolates ALL SQLite queries and transaction persistence behind dedicated Repository classes.
- Keeps Flask Controllers (and domain Models/Services) completely decoupled from raw SQL and storage.
- Exports: BaseRepository, UserRepository, StudentRepository, WebsiteAdminRepository,
  PasswordResetTokenRepository, AuditLogRepository, VenueRepository, EventRepository,
  EventRegistrationRepository, BookmarkRepository, EventProposalRepository,
  ClubRepository, MembershipRepository, AnnouncementRepository, BudgetRepository,
  QuestionAnswerRepository, ClubCharterRepository.
=========================================================================
"""
