<!-- =========================================================================
[B2-06a] BONUS 2 ONLY — Versioned SRS v2.0 Change Supplement
Target Export Filename: CSAI203_SRS_v2_Team17_202400725.pdf
Dedicated Branch: bonus/req-evolution (Owner: Abdelrahman Rabee — 202400911)
WARNING: Submit ONLY in the dedicated Bonus Moodle ZIP (NOT Phase 5 ZIP)!
========================================================================= -->

# Zewail Pulse — SRS v2.0 Requirements Evolution Supplement

> Merge this change supplement into the Phase 2 SRS (`CSAI203_SRS_Team17_202400725.pdf`),
> visually highlighting all v2.0 additions (`FR-21..FR-25`, 2 new Use Case Diagrams, and
> 5 IEEE Use Case Descriptions) and export as `CSAI203_SRS_v2_Team17_202400725.pdf`.

---

## 1. Change Log (v1.0 -> v2.0)
- Adds **5 new Functional Requirements (`FR-21` through `FR-25`)** bringing the total from 20 to **25 FRs**.
- Adds **2 new Use Case Diagrams** (**Figure 3.5**: Event Waitlist, Club Rating & Proposal Revision/Resubmission; **Figure 3.6**: Budget Governance & Strategy-Powered Smart Discovery).
- Adds **5 standardized IEEE Use Case Descriptions** (**UC-23** through **UC-27**).
- Updates the Conceptual Domain Model & Data Dictionary with additive evolution tables:
  - `EventWaitlist` (`waitlistID`, `student_id`, `event_id`, `joinedAt`, `status`, `promotedAt`)
  - `EventProposalRevision` (`revisionID`, `proposal_id`, `revisionNo`, `previousStatus`, `previousSnapshot`, `adminFeedbackAtTime`, `revisedAt`)
  - `ClubRating` (`ratingID`, `club_id`, `student_id`, `rating`)

---

## 2. Five New Functional Requirements (FR-21 to FR-25)

### FR-21: Event Waitlist & Automatic Seat Promotion *(Abdelrahman Rabee)*
- **Description:** When an approved event reaches zero available seats (`capacityStatus = 'Full'`), authenticated students not already registered may join a FIFO waitlist (`POST /api/events/<id>/waitlist`) and inspect or cancel their queue position (`GET/DELETE /api/events/<id>/waitlist`, `GET /api/events/<id>/waitlist/me`). Whenever a registered attendee withdraws (`DELETE /api/events/<id>/register`), the system atomically promotes the earliest `WAITING` student inside the same `BEGIN IMMEDIATE` transaction to `REGISTERED`, generates a unique `ZP-XXXX-XXXX` digital ticket code, updates the waitlist row to `PROMOTED`, and dispatches an email alert through `NotificationAdapter`.
- **Scenarios:** `21.1` Join FIFO Waitlist on Full Event; `21.2` Atomic Promotion & Ticket Email on Withdrawal; `21.3` Open-Event / Duplicate / Already-Registered Guard (`409`).

### FR-22: Club Member Star Rating *(Ahmad Magdy)*
- **Description:** Active non-officer club members can submit or update a 1–5 star rating for their club (`POST /api/clubs/<id>/rate`), persisted uniquely per `(club_id, student_id)` in `ClubRating`. Club directory and showcase APIs dynamically aggregate `ratingSum` and `ratingCount` alongside active member counts.
- **Scenarios:** `22.1` Active Member Submits 1–5 Star Rating; `22.2` Officer / Non-Member Rejection (`403`) & Out-of-Range Validation (`400`); `22.3` Directory Card Rating Display.

### FR-23: Edit & Resubmit Event Proposals with Revision History *(Abdelrahman Rabee)*
- **Description:** Authorized club officers can edit an existing `PENDING` proposal or edit and resubmit a `REJECTED` or `WITHDRAWN` proposal in place (`PUT /api/clubs/<club_id>/proposals/<proposal_id>`). Before updating, the backend atomically snapshots the prior proposal fields and admin feedback into `EventProposalRevision`, validates capacity and venue availability using `exclude_proposal_id` (preventing self-conflict), supports interchangeable conflict suggestion strategies (`earliest` / `same_time_next_days`), clears stale `adminFeedback` & `admin_id`, and resets `status` to `PENDING`. Officers may inspect revision logs via `GET /api/clubs/<club_id>/proposals/<proposal_id>/revisions`. `APPROVED` proposals remain locked (`409`).
- **Scenarios:** `23.1` Edit `PENDING` Proposal In-Place without Self-Conflict; `23.2` Resubmit `REJECTED`/`WITHDRAWN` Proposal with Revision Snapshot; `23.3` Approved Proposal / Conflict Guard (`409`) with Suggested Open Slots.

### FR-24: Club Budget Overspend Protection & Ledger Governance *(Ahmad Magdy)*
- **Description:** Extends the club budget ledger (FR-13) with real-time derived balance checks, categorized allocations, client-side over-budget confirmation warnings, and repository-backed financial summaries (`BudgetRepository`) so officers and treasurers catch budget overruns immediately while preserving complete auditability.
- **Scenarios:** `24.1` Categorized Expense Logging & Derived Balance Update; `24.2` Over-Budget Warning Flag (`budgetWarning = true`) & Confirmation Alert.

### FR-25: Personalized Event Recommendations (Strategy-Powered) *(Omar Ashraf)*
- **Description:** Provides a personalized "Recommended Events" widget on the student dashboard (`dashboard.html`) powered by `GET /api/events/recommendations?strategy=major|club|popularity` and Bonus 1D's **Strategy Design Pattern** (`EventRecommender` delegating to `MajorMatchStrategy`, `ClubAffinityStrategy`, or `PopularityStrategy`), switchable dynamically at runtime without reloading the page.
- **Scenarios:** `25.1` Major-Match Ranking (`strategy=major`); `25.2` Club-Affinity Ranking (`strategy=club`); `25.3` Popularity / Fill-Ratio Ranking (`strategy=popularity`) & Invalid Strategy Guard (`400`).

---

## 3. Two Additional Use Case Diagrams (v2.0)

### Figure 3.5 — Event Waitlist, Club Rating & Proposal Revision Boundary
```mermaid
flowchart LR
    Student([Student])
    Officer([Club Officer])
    Mail(["&lt;&lt;System&gt;&gt; NotificationAdapter"])

    subgraph ZewailPulse_v2_A["Zewail Pulse v2.0 — Waitlist, Ratings & Proposal Revisions"]
        UC23(["UC-23: Join / Leave Event Waitlist"])
        UC23_EXT(["Auto-Promote FIFO Seat &amp; Issue Ticket"])
        UC24(["UC-24: Submit Club Star Rating"])
        UC25(["UC-25: Edit &amp; Resubmit Event Proposal"])
        UC25_INC(["Check Venue Conflict &amp; Suggest Slots"])
        UC25_REV(["Snapshot Proposal Revision History"])
    end

    Student --> UC23
    Student --> UC24
    Officer --> UC25
    UC23_EXT -. "&lt;&lt;extend&gt;&gt; on withdrawal" .-> UC23
    UC23_EXT --> Mail
    UC25 -. "&lt;&lt;include&gt;&gt;" .-> UC25_INC
    UC25 -. "&lt;&lt;include&gt;&gt;" .-> UC25_REV
```

### Figure 3.6 — Budget Governance & Smart Discovery Boundary
```mermaid
flowchart LR
    Student([Student])
    Officer([Club Officer / Treasurer])

    subgraph ZewailPulse_v2_B["Zewail Pulse v2.0 — Budget Alerts & Personalized Discovery"]
        UC26(["UC-26: Log Categorized Budget Entry &amp; Inspect Over-Budget Alerts"])
        UC27(["UC-27: View Personalized Event Recommendations"])
        UC27_STRAT(["Switch Runtime Ranking Strategy (Major / Club / Popularity)"])
    end

    Officer --> UC26
    Student --> UC27
    UC27_STRAT -. "&lt;&lt;extend&gt;&gt;" .-> UC27
```

---

## 4. Standardized IEEE Use Case Descriptions (UC-23 to UC-27)

### UC-23: Join / Leave Event Waitlist & Automatic Seat Promotion (FR-21)
| Field | Specification |
| :--- | :--- |
| **Use Case ID & Name** | UC-23: Event Waitlist & Automatic FIFO Seat Promotion |
| **Primary Actor(s)** | Authenticated Student |
| **Secondary Actor(s)** | `NotificationAdapter` (SMTP / Mock Email Service) |
| **Preconditions** | Event is `APPROVED` and full (`registeredCount >= capacity`); student is authenticated and not already registered. |
| **Main Success Scenario** | 1. Student opens a full event on `event-details.html` and clicks **Join Waitlist**.<br>2. Client sends `POST /api/events/<id>/waitlist`.<br>3. `EventWaitlist.joinWaitlist()` inserts a `WAITING` row in `EventWaitlist` and returns 1-based FIFO position.<br>4. Later, a registered attendee sends `DELETE /api/events/<id>/register`.<br>5. Inside the same `BEGIN IMMEDIATE` transaction, `EventWaitlist.promoteNextInLine()` promotes the #1 waiting student to `REGISTERED` with a unique `ZP-XXXX-XXXX` ticket and marks the waitlist row `PROMOTED`.<br>6. `EventController` dispatches a confirmation email containing the ticket code via `EmailService.get_adapter().send(...)`. |
| **Alternative / Exception Flows** | - **A1 (Leave Waitlist):** Student sends `DELETE /api/events/<id>/waitlist` -> waitlist row marked `CANCELLED`, positions shift up.<br>- **E1 (Open Event / Duplicate / Already Registered):** Backend returns HTTP `409 Conflict` with descriptive message.<br>- **E2 (Unauthenticated):** `@require_student` returns HTTP `401 Unauthorized`. |
| **Postconditions** | Waitlist queue reflects FIFO order; promoted student holds a valid `EventRegistration` and receives an email notification. |

### UC-24: Submit Club Member Star Rating (FR-22)
| Field | Specification |
| :--- | :--- |
| **Use Case ID & Name** | UC-24: Submit or Update Club Star Rating |
| **Primary Actor(s)** | Active Non-Officer Club Member |
| **Preconditions** | Student has an `ACTIVE` membership in the target club with no officer role title. |
| **Main Success Scenario** | 1. Member opens `club-portal.html?id=<club_id>` and chooses a rating (1–5 ★) then clicks **Rate**.<br>2. Client sends `POST /api/clubs/<id>/rate` with `{ "rating": 4 }`.<br>3. `ClubRepository.rate_club()` validates active non-officer membership and performs an upsert into `ClubRating`.<br>4. System returns `200 OK` with updated `ratingSum` and `ratingCount`, reflected on `clubs.html`. |
| **Alternative / Exception Flows** | - **E1 (Officer or Non-Member):** Returns HTTP `403 Forbidden`.<br>- **E2 (Invalid Rating < 1 or > 5):** Returns HTTP `400 Bad Request`. |
| **Postconditions** | One unique rating per `(club_id, student_id)` is persisted in `ClubRating`. |

### UC-25: Edit & Resubmit Event Proposal (FR-23)
| Field | Specification |
| :--- | :--- |
| **Use Case ID & Name** | UC-25: Edit & Resubmit Event Proposal with Revision Snapshot |
| **Primary Actor(s)** | Active Club Officer |
| **Preconditions** | Officer is authenticated for the club owning the target proposal; proposal status is `PENDING`, `REJECTED`, or `WITHDRAWN`. |
| **Main Success Scenario** | 1. Officer clicks **Edit** or **Edit & Resubmit** on a proposal card in `proposals.html`.<br>2. Form switches to editing mode (`#proposalFormTitle`, `#cancelEditBtn`) and runs live conflict checks with `excludeProposalId` and selected `VenueSlotStrategy`.<br>3. Officer submits updated details (`PUT /api/clubs/<club_id>/proposals/<proposal_id>`).<br>4. Inside an atomic transaction, `EventProposal.editAndResubmit()` saves a JSON snapshot + prior feedback into `EventProposalRevision`, verifies capacity and venue availability excluding the proposal's own hold, resets `status = 'PENDING'`, and clears `admin_id` & `adminFeedback`.<br>5. System returns `200 OK` with the updated proposal. |
| **Alternative / Exception Flows** | - **E1 (Venue Conflict):** Returns HTTP `409 Conflict` with conflicting bookings and `suggestedSlots` from `EarliestOpenSlotStrategy` or `SameTimeNextDaysStrategy`.<br>- **E2 (Proposal Already `APPROVED`):** Edit rejected with HTTP `409 Conflict`.<br>- **E3 (Proposal Not Found):** Returns HTTP `404 Not Found`. |
| **Postconditions** | Proposal is back in `PENDING` state with an immutable revision record stored in `EventProposalRevision`. |

### UC-26: Categorized Budget Entry & Over-Budget Warning (FR-24)
| Field | Specification |
| :--- | :--- |
| **Use Case ID & Name** | UC-26: Log Budget Entry & Trigger Over-Budget Governance Alert |
| **Primary Actor(s)** | Club Officer / Club Treasurer |
| **Preconditions** | Actor holds active officer/treasurer authorization for the club. |
| **Main Success Scenario** | 1. Officer submits an `ALLOCATION` or `EXPENSE` entry via `POST /api/clubs/<id>/budget`.<br>2. `BudgetEntry.add()` validates positive amount and allocation category, checks derived balance via `BudgetRepository.compute_derived_summary()`, and flags `budgetWarning = true` if an expense exceeds remaining balance.<br>3. Entry is saved via `BudgetRepository.insert_entry()` and returned (`201 Created`) with updated derived totals. |
| **Alternative / Exception Flows** | - **A1 (UI Over-Budget Prompt):** `club-content.js` warns via confirmation dialog when entered expense exceeds current balance before submitting.<br>- **E1 (Non-Positive Amount / Unauthorized):** Returns `400 Bad Request` / `403 Forbidden`. |
| **Postconditions** | Ledger entry persisted and derived club balance reflects all allocations and expenses. |

### UC-27: View Personalized Event Recommendations (FR-25)
| Field | Specification |
| :--- | :--- |
| **Use Case ID & Name** | UC-27: Strategy-Powered Personalized Event Recommendations |
| **Primary Actor(s)** | Authenticated Student |
| **Preconditions** | Student is signed in and viewing `dashboard.html`. |
| **Main Success Scenario** | 1. Dashboard loads `#recommendedEventsPanel` and requests `GET /api/events/recommendations?strategy=major&limit=4`.<br>2. `EvolutionController` builds `EventRecommender.from_name(strategy)` using the requested Strategy (`MajorMatchStrategy`, `ClubAffinityStrategy`, or `PopularityStrategy`).<br>3. Strategy ranks open approved upcoming events using student profile major, active/pending club memberships, or capacity fill ratio and attaches a human-readable `recommendationReason`.<br>4. Student clicks another strategy pill (**By My Major**, **By My Clubs**, **Trending**) to switch ranking policies at runtime without reloading the page. |
| **Alternative / Exception Flows** | - **E1 (Unknown Strategy Name or Invalid Limit):** Returns HTTP `400 Bad Request`.<br>- **E2 (Unauthenticated):** Returns HTTP `401 Unauthorized`. |
| **Postconditions** | Ranked recommendations and active strategy badge render in the dashboard sidebar. |
