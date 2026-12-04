// ============================================================================
// Zewail Pulse — ProfileView Component Template (FR-03)
// Reference: SDD Table 4.1, Figure 4.2 & SRS FR-03
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-37] Student Profile Settings & Avatar Uploader (< 2MB JPG/PNG)
// What needs to be built here:
// - On mount: GET /api/students/me and populate form fields (read-only studentID/email,
//   editable phoneNumber, major, cohortYear 2020-2030, bio max 500 chars with live char counter).
// - Save Details button -> PUT /api/students/me with success/error toast.
// - Avatar Upload widget: client-side hint & pre-check for JPEG/PNG only and size < 2MB (Scenario 3.2),
//   multipart POST /api/students/me/avatar, and immediate avatar preview refresh + AuthContext update.
