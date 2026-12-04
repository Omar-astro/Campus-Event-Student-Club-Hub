# ============================================================================
# Zewail Pulse — Student Domain Model Template (FR-01, FR-03, FR-04)
# Reference: SDD Figure 4.2, Table 4.1 & Section 4.4.3 (Table: Student)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-18] Student Profile Persistence & Avatar Validation (FR-03)
# What needs to be built here:
# - Define class Student with attributes: studentID (9 chars '202XXXXXX'), userID, fullName,
#   phoneNumber, major, cohortYear (2020-2030), bio (max 500 chars), profilePicture.
# - getByUserId(user_id) and getByStudentId(student_id).
# - updateProfile(student_id, phone_number, major, cohort_year, bio): validate cohortYear in 2020..2030,
#   bio length <= 500, phoneNumber format/length <= 15, and persist to Student table.
# - validateAvatar(file_stream, filename, max_bytes=2*1024*1024): inspect magic bytes / Pillow Image.verify()
#   to strictly accept JPEG/PNG only (reject spoofed extensions or > 2MB files per Scenario 3.2),
#   sanitize output filename, and return validated image metadata.
# - updateProfilePicture(student_id, relative_path): store avatar path in Student.profilePicture.

# [PH-19] Student Centralized Dashboard Aggregation (FR-04)
# What needs to be built here:
# - getDashboardData(student_id): execute optimized indexed queries returning:
#   1) active_registrations (joined with Event & Venue, chronological, including ticketCode),
#   2) bookmarked_events (joined with Event & Venue, chronological),
#   3) club_memberships (ACTIVE & PENDING rows joined with Club, including officerRoleTitle),
#   4) unread_announcements & answered_qa_badges (count/items from Announcement & QuestionAnswer tables
#      for student's active clubs, returning 0/empty gracefully when none exist in Phase 4 seed),
#   5) discovery_recommendations (upcoming events / open clubs when student has 0 activities per UC-04 Ext 2a).
