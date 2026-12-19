<!-- =========================================================================
[B2-06a] BONUS 2 ONLY — Versioned SRS v2.0 Change Supplement Template
Target Export Filename: CSAI203_SRS_v2_Team17_202400725.pdf
Dedicated Branch: bonus/req-evolution
STATUS: [PROPOSED FR-21..FR-25 — CONFIRM OR REPLACE BEFORE FINALIZING PDF]
WARNING: Submit ONLY in the dedicated Bonus Moodle ZIP (NOT Phase 5 ZIP)!
========================================================================= -->

# Zewail Pulse — SRS v2.0 Requirements Evolution Supplement

> Merge this change supplement into the Phase 2 SRS (`CSAI203_SRS_Team17_202400725.pdf`),
> visually highlighting all v2.0 additions (FR-21..FR-25, 2 new Use Case Diagrams, and
> IEEE Use Case Descriptions) and export as `CSAI203_SRS_v2_Team17_202400725.pdf`.

## 1. Change Log (v1.0 -> v2.0)
- Adds **5 new Functional Requirements (FR-21 through FR-25)** bringing total from 20 to **25 FRs**.
- Adds **2 new Use Case Diagrams** (Figure 3.5: Waitlist, Feedback & Proposal Resubmission; Figure 3.6: Budget Analytics & Smart Discovery).
- Adds **5 standardized IEEE Use Case Descriptions** (UC-23 through UC-27).
- Updates Conceptual Domain Model & Data Dictionary with `EventWaitlist`, `EventFeedback`, and `BudgetEntry.spendingCategory`.

## 2. Five Proposed New Functional Requirements (FR-21 to FR-25)

### FR-21: Event Waitlist & Automatic Seat Promotion
- **Description:** When an approved event reaches zero available seats, authenticated students may join a FIFO waitlist. Whenever a registered attendee withdraws, the system atomically promotes the earliest waitlisted student to `REGISTERED`, issues a unique digital ticket code, and dispatches an instant promotion notification email.
- **Scenarios:** 21.1 Join Waitlist on Full Event; 21.2 Automatic FIFO Promotion upon Withdrawal; 21.3 Duplicate/Open-Event Waitlist Guard.

### FR-22: Post-Event Attendee Ratings & Feedback Reviews
- **Description:** Students who attended an event (marked `PRESENT` or registered for a completed event) can submit a single 1–5 star rating and optional review comment (<= 500 chars). The event showcase dynamically derives the average rating, review count, and star distribution.
- **Scenarios:** 22.1 Valid Attendee Review Submission; 22.2 Duplicate Review / Non-Attendee Block; 22.3 Derived Rating Summary Display.

### FR-23: Edit & Resubmit Event Proposals
- **Description:** Authorized club officers can edit an existing `PENDING` proposal (to adjust title, description, category, venue, date, time window, or expected attendance) or edit and resubmit a `REJECTED` / `WITHDRAWN` proposal from the proposal portal (`proposals.html`). The backend atomically validates venue capacity and availability using `exclude_proposal_id` so the proposal does not conflict with its own slot, clears previous `adminFeedback`, and sets `status` back to `PENDING`. `APPROVED` proposals remain locked from editing.
- **Scenarios:** 23.1 Edit `PENDING` Proposal In-Place without Self-Conflict; 23.2 Edit & Resubmit `REJECTED`/`WITHDRAWN` Proposal to `PENDING`; 23.3 Approved Proposal / Non-Officer Edit Block (409/403).

### FR-24: Club Budget Category Analytics & Low-Balance Threshold Alerts
- **Description:** Extends the club budget ledger (FR-13) with itemized spending categories (`Equipment`, `Catering`, `Venue`, `Marketing`, `Operations`, `Other`) and a treasurer-configurable minimum balance alert threshold. The portal derives category totals/percentages and displays an alert when derived balance falls below the threshold.
- **Scenarios:** 24.1 Categorized Expense Logging & Breakdown; 24.2 Low-Balance Threshold Alert Trigger.

### FR-25: Personalized Event Recommendations (Strategy-Powered)
- **Description:** Provides a personalized "Recommended For You" event feed on the student dashboard powered by interchangeable ranking strategies (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`), allowing students to switch recommendation criteria dynamically without page reload.
- **Scenarios:** 25.1 Major-Based Ranking; 25.2 Club-Affinity Ranking; 25.3 Runtime Strategy Switch to Popularity.

## 3. Two Additional Use Case Diagrams to Draw (Draw.io)
- **Figure 3.5:** *Event Waitlist, Post-Event Feedback & Proposal Resubmission Boundary* (Actors: Student, Club Officer, `<<System>> Email Service`; Use Cases: UC-23 Join/Leave Waitlist `<<extend>>` Auto-Promote Seat, UC-24 Rate & Review Event, UC-25 Edit & Resubmit Event Proposal).
- **Figure 3.6:** *Budget Analytics & Smart Discovery Boundary* (Actors: Student, Club Treasurer, Club Officer; Use Cases: UC-26 Inspect Budget Analytics & Set Threshold, UC-27 View Personalized Event Recommendations).

## 4. IEEE Use Case Descriptions to Complete (UC-23 to UC-27)
- Follow the exact IEEE table format from Phase 2 SRS Section 3.2.2 for UC-23, UC-24, UC-25, UC-26, and UC-27.
