# ============================================================================
# Zewail Pulse — Club Domain Model Template (FR-09, FR-10, FR-12)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: Club)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-57] Club Directory Filtering & Public Showcase Retrieval (FR-09)
# What needs to be built here:
# - Define class Club with attributes: clubID, name, category ('ENGINEERING'/'SCIENCE'/'ARTS'/'COMMUNITY'),
#   mission, vision, logo, bannerImage, recruitmentStatus ('OPEN'/'BY_APPLICATION'/'CLOSED'),
#   meetingSchedule, contactEmail, facultyAdvisorName.
# - listClubs(category=None, search=None): query clubs with optional category/search filter and active member counts.
# - getById(club_id): return full Club showcase details including active executive officer roster and advisor info.

# [PH-58] Club Recruitment Policy & Roster Helpers (FR-09, FR-10, FR-12)
# What needs to be built here:
# - isAccepting(club_id): return recruitmentStatus if in ('OPEN', 'BY_APPLICATION'), else False/CLOSED.
# - getActiveMembers(club_id): list ACTIVE Membership rows joined with Student details.
# - getOfficers(club_id): list ACTIVE Membership rows where officerRoleTitle IS NOT NULL.
