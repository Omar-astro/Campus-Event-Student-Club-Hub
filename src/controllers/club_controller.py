# ============================================================================
# Zewail Pulse — ClubController Flask Blueprint Template (FR-09)
# Reference: SDD Table 4.1, Figure 4.2 & SRS FR-09
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-62] GET /api/clubs & GET /api/clubs/<club_id> — Club Directory & Showcase (FR-09)
# What needs to be built here:
# - GET /api/clubs (public Student & Visitor access): parse optional category
#   ('ENGINEERING', 'SCIENCE', 'ARTS', 'COMMUNITY') and search query; call Club.listClubs(...)
#   and return clubs with logos, category, recruitmentStatus badges, and active member counts.
# - GET /api/clubs/<int:club_id> (public): call Club.getById(club_id); return 404 if not found,
#   include mission, vision, meetingSchedule, contactEmail, facultyAdvisorName, officer roster,
#   and current logged-in student's membership status/role if authenticated.
#   (Note: Club branding & recruitment toggle FR-15 routes will be added in Phase 5.)
