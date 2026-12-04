// ============================================================================
// Zewail Pulse — Student Profile Frontend Script Template (FR-03)
// Target Page: src/views/profile.html
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-36] Profile Hydration, Metadata Update & <2MB JPG/PNG Avatar Upload Logic
// What needs to be built here:
// - On page load: fetch GET /api/students/me (and dashboard counts) to populate read-only fields
//   (#profileFullName, #profileStudentId, #profileEmail), editable fields (#phoneInput, #majorSelect,
//   #cohortInput, #bioTextarea), avatar image (#profileAvatarImg), and quick stats (#statActiveClubs, #statEventRsvps).
// - Live character counter on #bioTextarea enforcing max 500 characters.
// - Save Changes button (#saveProfileBtn): validate cohortYear (2020-2030) and phone format,
//   send PUT /api/students/me, and show success/error toast.
// - Discard Changes button (#discardBtn): revert editable fields back to last fetched server state.
// - Avatar Upload (#avatarFileInput): client-side check for image/jpeg or image/png and size < 2MB (Scenario 3.2),
//   upload via multipart FormData POST /api/students/me/avatar, and refresh avatar preview & header thumbnail.
