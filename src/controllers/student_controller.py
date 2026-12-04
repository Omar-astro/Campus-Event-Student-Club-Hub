# ============================================================================
# Zewail Pulse — StudentController Flask Blueprint Template (FR-03, FR-04)
# Reference: SDD Table 4.1, Figure 4.2 & SRS FR-03 / FR-04
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-26] Profile Retrieval, Metadata Update & Avatar Upload (FR-03)
# What needs to be built here:
# - GET /api/students/me (@require_student): return current Student profile + User email.
# - PUT /api/students/me (@require_student): validate phoneNumber, major, cohortYear (2020-2030),
#   and bio (<= 500 chars); call Student.updateProfile(...) and return updated profile (200 OK / 400 Bad Request).
# - POST /api/students/me/avatar (@require_student): accept multipart/form-data image file,
#   call Student.validateAvatar() (strictly JPEG/PNG MIME & magic-byte check, < 2MB per Scenario 3.2),
#   save sanitized file under UPLOAD_FOLDER/avatars/, call Student.updateProfilePicture(), and return 200 with new URL.

# [PH-27] Centralized Dashboard Feed & Unread Badge Clearance (FR-04)
# What needs to be built here:
# - GET /api/students/me/dashboard (@require_student): call Student.getDashboardData(studentID)
#   returning upcoming registered events + digital tickets, bookmarked events, active/pending club memberships,
#   executive officer roles, unread announcement/Q&A badges, and recommendations when empty (< 2.0s per NFR-1).
# - POST /api/students/me/badges/clear (@require_student): mark inspected club announcement or Q&A badge
#   as viewed/cleared for the session/user and return updated unread badge count (Scenario 4.2).
