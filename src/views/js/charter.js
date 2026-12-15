/* =========================================================================
 * [P5-26] View JS: Club Charter Application Portal ("Found a Club") (FR-18)
 * Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
 * =========================================================================
 * What needs to be built here:
 * 1. Verify authenticated student session via /api/auth/me.
 * 2. Debounced live club name uniqueness check on #proposedClubName calling
 *    GET /api/charters/check-name?name=... and updating #clubNameAvailabilityBadge.
 * 3. Wire #charterApplicationForm submit to POST /api/charters:
 *    - Client-side validation for @zewailcity.edu.eg advisor email & http/https constitution URL.
 *    - Handle 201 Created and 409 Duplicate Club Name errors cleanly.
 * 4. Hydrate #myChartersList from GET /api/charters/mine:
 *    - Show status pills (PENDING, APPROVED, REVISION_REQUESTED, REJECTED) & admin feedbackNotes.
 *    - Wire "Edit & Resubmit" flow for REVISION_REQUESTED charters -> PUT /api/charters/<id>.
 * ========================================================================= */
