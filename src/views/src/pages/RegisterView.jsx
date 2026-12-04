// ============================================================================
// Zewail Pulse — RegisterView Component Template (FR-01)
// Reference: SDD Table 4.1, Figure 4.2 & SRS FR-01
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-35] Student Self-Registration Form & Client-Side Validation Hints
// What needs to be built here:
// - Controlled form inputs: 9-digit Student ID (pattern 202XXXXXX), Full Name,
//   Institutional Email (@zewailcity.edu.eg), Password, Confirm Password.
// - Client-side validation hints (UI only; business validation remains in backend):
//   highlight domain rule (@zewailcity.edu.eg) and live checklist for 8+ chars, 1 uppercase, 1 digit, 1 symbol.
// - On submit: POST /api/auth/register; display field-specific 400/409 errors if returned,
//   or update AuthContext and redirect immediately to /dashboard (instant activation per FR-01).
