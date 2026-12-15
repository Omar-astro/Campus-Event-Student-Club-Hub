/* =========================================================================
 * [P5-34] View JS: Admin Governance Console Wiring (FR-17, FR-19, FR-20)
 * Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
 * =========================================================================
 * What needs to be built here:
 * 1. Guard page on load via GET /api/auth/me: if user.role !== 'ADMIN', redirect to dashboard.html.
 * 2. Tab switcher for all 5 governance tabs (Proposals, Charters, Official Events, Moderation, Admins/Audit).
 * 3. Tab 1 — Event Proposals & Cancellation (FR-17):
 *    - Load GET /api/admin/proposals; wire Approve -> POST /api/admin/proposals/<id>/approve,
 *      Reject (requiring non-empty feedback) -> POST /api/admin/proposals/<id>/reject.
 *    - Load active events from GET /api/events; wire Cancel Event -> POST /api/admin/events/<id>/cancel
 *      and show notified student count in toast.
 * 4. Tab 2 — Club Charters (FR-19):
 *    - Load GET /api/admin/charters; wire Approve (one-click Club creation + President promotion),
 *      Request Revision (mandatory feedback), and Reject (mandatory feedback).
 * 5. Tab 3 — Official University Events (FR-20):
 *    - Populate venues from GET /api/venues; wire #officialEventForm -> POST /api/admin/events/official.
 * 6. Tab 4 — Q&A Forum Moderation (FR-20):
 *    - Load GET /api/admin/qa; wire "Hide Post" modal -> POST /api/admin/qa/<id>/hide with rationale.
 * 7. Tab 5 — Admin Accounts & Audit Log (FR-20):
 *    - Load GET /api/admin/admins; wire Deactivate -> DELETE /api/admin/admins/<id> (handle 409 Invariant alert).
 *    - Load GET /api/admin/audit-logs with actionType filter.
 * ========================================================================= */
