<!-- =========================================================================
[B2-06b] BONUS 2 & BONUS 1 — Versioned Design Document v2.0 Supplement
Target Export Filename: CSAI203_Design_v2_Team17_202400725.pdf
Dedicated Branch: bonus/req-evolution (consolidating Bonus 1A-1D + Bonus 2)
WARNING: Submit ONLY in the dedicated Bonus Moodle ZIP (NOT Phase 5 ZIP)!
========================================================================= -->

# Zewail Pulse — System Design Document v2.0 Supplement

> Update the Phase 3 Design Document (`CSAI203_Design_Document_Team17.pdf`) with all
> refactored Flask architecture changes from **Bonus 1A–1D** and new features from
> **Bonus 2 (FR-21..FR-25)**, highlight all changes, and export as
> `CSAI203_Design_v2_Team17_202400725.pdf`.

## 1. Refactored Flask Architecture (Bonus 1A–1D)
- **1A — Modular Flask Blueprints:** All routes split across domain Blueprints (`auth_bp`, `student_bp`, `event_bp`, `club_bp`, `membership_bp`, `content_bp`, `budget_bp`, `proposal_bp`, `charter_bp`, `admin_bp`, `evolution_bp`, `system_bp`) with zero inline routes in `app.py`.
- **1B — Application Factory (`create_app(config_name)`):** Show `create_app("development"|"testing"|"production")` wiring `src/config.py`, `src/extensions.py`, Blueprints, Repositories, and Error Handlers without global state.
- **1C — Repository Layer (`src/repositories/`):** Show MVC + Repository separation (`View -> Controller Blueprint -> Model/Service -> Repository -> DatabaseManager -> SQLite`).
- **1D — Design Patterns:**
  - **Singleton:** `DatabaseManager` managing connection lifecycle & `BEGIN IMMEDIATE` transactions.
  - **Adapter:** `NotificationAdapter` (`SMTPNotificationAdapter` / `MockNotificationAdapter`) decoupled from `EmailService`.
  - **Strategy:** `EventRecommendationStrategy` (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`) & `VenueSlotStrategy`.

## 2. Updated UML Diagrams Required (Draw.io -> Embed in Design v2.0 & Bonus Report)
1. **Updated Detailed Class Diagram (Figure 4.2 v2.0):**
   - Add `ApplicationFactory (create_app)` & `Extensions`.
   - Add `BaseRepository` + concrete Repositories (`IdentityRepository`, `EventRepository`, `ClubRepository`).
   - Add `DatabaseManager <<Singleton>>`, `NotificationAdapter <<Adapter>>`, `EventRecommendationStrategy <<Strategy>>`.
   - Add Bonus 2 entities (`EventWaitlist`, `EventFeedback`, `EvolutionController`).
2. **New Sequence Diagram(s) (At least 1 required; recommended 2):**
   - **Figure 4.9 (NEW):** *Event Withdrawal & Atomic Waitlist Auto-Promotion (FR-21 + Repository + Singleton + Adapter)* — traces `EventDetailView -> EventController -> EventRegistrationRepository -> EventWaitlistRepository -> DatabaseManager (BEGIN IMMEDIATE) -> NotificationAdapter (SMTP/Mock)`.
   - **Figure 4.10 (NEW):** *Strategy-Powered Personalized Event Recommendations (FR-25 + Blueprint + Strategy + Repository)* — traces `DashboardView -> EvolutionController -> EventRecommender -> MajorMatchStrategy/ClubAffinityStrategy -> EventRepository`.

## 3. Updated ERD & Data Dictionary (v2.0)
- Add `EventWaitlist`, `EventFeedback`, `BudgetEntry.spendingCategory`, and `Club.budgetAlertThreshold` to Figure 4.14 and Section 4.4.3.
