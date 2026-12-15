/* =========================================================================
 * [P5-16] View JS: Club Announcements, Q&A Forum, Budget Ledger & Branding
 * Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
 * =========================================================================
 * What needs to be built here (FR-13, FR-14, FR-15):
 * 1. Showcase Page Wiring (club-showcase.html):
 *    - Render club bannerImage hero (fallback gradient if empty).
 *    - Load & render pinned-first Announcements from GET /api/clubs/<id>/announcements.
 *    - Load & render Public Q&A Forum from GET /api/clubs/<id>/qa with Active / Resolved tabs,
 *      officer role title badges on authoritative replies, and Ask Question form (POST /api/clubs/<id>/qa).
 * 2. Club Portal Officer & Treasurer Wiring (club-portal.html):
 *    - Announcements Composer (POST /api/clubs/<id>/announcements) + Pin/Unpin toggle + Delete.
 *    - Q&A Officer Queue: answer unanswered questions (POST /api/clubs/<id>/qa/<qa_id>/answer)
 *      and toggle Resolved status (PATCH /api/clubs/<id>/qa/<qa_id>/resolve).
 *    - Budget Ledger Panel (FR-13):
 *      - Hydrate entries + derived summary (totalAllocations, totalExpenses, budgetBalance)
 *        from GET /api/clubs/<id>/budget.
 *      - Show Treasurer add-entry form (ALLOCATION / EXPENSE, amount > 0, description, date)
 *        calling POST /api/clubs/<id>/budget and surfacing low-balance warnings.
 *    - Branding & Recruitment Settings Panel (FR-15):
 *      - Edit mission, vision, meetingSchedule, contactEmail -> PUT /api/clubs/<id>/showcase.
 *      - Upload banner (< 2MB JPG/PNG client check) -> POST /api/clubs/<id>/banner (FormData).
 *      - Toggle recruitmentStatus (OPEN / BY_APPLICATION / CLOSED) -> PATCH /api/clubs/<id>/recruitment.
 * ========================================================================= */
