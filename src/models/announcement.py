"""
=========================================================================
[P5-07] Model: Announcement (FR-13 — Club Announcements & Pinning)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS FR-13, UC-13 & SDD Section 4.2.2 / 4.4.3):
- Table: Announcement (announcementID, club_id, author_id, title, content, publishDate, isPinned)
- Class: Announcement
  Methods to implement:
  1. publish(club_id, author_id, title, content, is_pinned=False):
     - Validate non-empty title (<= 120 chars) and non-empty content.
     - Insert Announcement row inside write_transaction() with publishDate = datetime('now').
     - Return serialized announcement dict with author fullName and officerRoleTitle.
  2. pin(announcement_id, club_id, is_pinned=True):
     - Toggle isPinned (0/1) for an announcement belonging to club_id.
     - Raise ValueError / LookupError if announcement not found in club.
  3. listByClub(club_id, limit=50):
     - Query announcements for club_id joined with Student/Membership for author attribution.
     - MUST sort pinned notices first: ORDER BY a.isPinned DESC, a.publishDate DESC, a.announcementID DESC.
  4. delete(announcement_id, club_id):
     - Remove an announcement belonging to club_id (authorized officers only).

Notes:
- Keep zero HTTP/Flask logic in this Model; raise ValueError/LookupError on rule violations.
- Student.getDashboardData() already queries Announcement for unread dashboard badges.
=========================================================================
"""
