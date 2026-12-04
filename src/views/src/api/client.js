// ============================================================================
// Zewail Pulse — REST/JSON API Client Wrapper Template
// Reference: SDD Figure 4.1 (View -> Controller HTTPS REST/JSON)
// Note: Code removed — placeholder comments only.
// ============================================================================

// [PH-32] Centralized Fetch Wrapper & HTTP Error Normalizer
// What needs to be built here:
// - Implement apiRequest(path, options) using fetch with credentials: 'include' (session cookie support)
//   and Content-Type: application/json (skipping Content-Type when body is FormData for avatar uploads).
// - Parse JSON responses cleanly; throw structured ApiError with status (400, 401, 403, 404, 409, 423, 500)
//   and user-friendly message (never raw stack traces).
// - Enforce MVC boundary: React Views must ONLY communicate with Flask Controllers through this API client.
