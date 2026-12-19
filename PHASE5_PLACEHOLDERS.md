# Zewail Pulse — Phase 5 & Bonus Placeholder Index + 3-Person Vertical Split

**Project:** Zewail Pulse (Campus Event & Student Club Hub) — CSAI 203 **Phase 5 (Final Delivery — 30% / 6 Grades)** + **Optional Bonus Opportunities (Up to +5 Grades)**  
**Team 17:** Omar Ashraf (`202400725`), Abdelrahman Rabee (`202400911`), Ahmad Magdy (`202400517`)

---

## Current Project Audit (Completed in Phase 4 vs. Missing for Phase 5 + Bonus)

### Already Completed on `main` (Phase 4 Baseline — Verified)
- **FR-01 to FR-12 (12 of 20 SRS FRs = 60%):** Fully implemented end-to-end across Models, Controllers, HTML/CSS/JS Views (including `src/views/js/clubs.js`), and Automated Tests (`27 passed` via `python -m pytest -v`).
- **Database Schema (`deployment/schema.sql`):** All 16 SDD tables already exist (2 minor CHECK constraint alignments needed in `P5-01`: `ClubCharterRequest.status` needs `'REVISION_REQUESTED'`, and `BudgetEntry.entryType` should align `'ALLOCATION'`/`'EXPENSE'`).
- **Core Flask App (`src/app.py`, `src/config.py`, `src/db.py`, `src/services/`):** MVC folders, 10 of 16 Models, 5 of 10 Controllers, `EmailService`, and APScheduler `scheduler.py` are working.

### Missing for **Phase 5 Mandatory Final Delivery**
1. **8 Remaining SRS Functional Requirements (`FR-13` through `FR-20`):** 6 remaining Models (`Announcement`, `BudgetEntry`, `QuestionAnswer`, `EventProposal`, `ClubCharterRequest`, `WebsiteAdmin`), 5 remaining Controllers (`ContentController`, `BudgetController`, `ProposalController`, `CharterController`, `AdminController`), 3 new Views (`proposals.html`, `charter.html`, `admin.html`) + showcase/portal updates, and automated unit tests.
2. **Containerization (`Dockerfile`, `.dockerignore`, `docker-compose.yml`):** Deployment-ready Docker build with `/api/health` verification.
3. **Automated CI/CD Pipeline (`.github/workflows/ci.yml`):** Triggers on every `push` and `pull_request` to (1) run `pytest` and (2) build & verify the Docker image.
4. **NFR-1 to NFR-5 Empirical Verification:** Locust 200-user load test, security audit suite, Lighthouse/360px accessibility checklist, fault-recovery (< 5s, 0 stack traces) test, and 50-thread concurrency stress test.
5. **Documentation & Final Report:** Complete `deployment/setup_instructions.md`, update root `README.md`, and produce `CSAI203_FinalReport_Team17_202400725.pdf` (5–8 pages).

### Missing for **Optional Bonus Opportunities (Each Section Separable Below)**
- **Bonus 1A (+0.5):** Complete Flask Blueprints modularization (zero inline routes left in `app.py`).
- **Bonus 1B (+1.0):** Clean `create_app(config_name)` Application Factory with lazy extensions (`src/extensions.py`) & zero global state.
- **Bonus 1C (+1.0):** Dedicated `src/repositories/` layer isolating all SQLite queries from Controllers/Models.
- **Bonus 1D (+0.5):** At least 2 design patterns from `{Singleton, Adapter, Strategy}` (we prepared slots for all 3 in `src/patterns/`).
- **Bonus 2 (+1.0):** Requirements Evolution — **5 NEW FRs (`FR-21`..`FR-25`)** + 4+ new pytest tests + `SRS_v2.pdf` + `Design_v2.pdf` (see dedicated proposal section below to confirm or swap!).
- **Bonus 3 (+1.0):** `app.test_client()` E2E integration suite + `pytest-cov` in GitHub Actions proving **>= 80% coverage across `src/controllers` and `src/repositories`**.

> **CRITICAL COURSE RULES (Do Not Violate!):**
> 1. **Dedicated Bonus Branches Are Mandatory:** Every Bonus item MUST be developed on a clearly prefixed `bonus/*` branch so TAs can distinguish baseline Phase 5 from Bonus work. No separate `bonus/*` branches = **0 bonus grades**.
> 2. **Branch Retention Policy:** Merge all `feature/p5-*` and `bonus/*` branches into `main` via descriptive Pull Requests, and **NEVER delete any branch** after merging.
> 3. **Moodle Submission Separation:** Submit **Phase 5** (`Team17_Phase5.zip` with `FinalReport.pdf`, NO bonus reports or v2 docs) to the Phase 5 Moodle link, and submit **Bonus** (`CSAI203_Bonus_Team17_202400725.zip` with `BonusReport`, `SRS_v2`, `Design_v2`, and bonus-integrated code/tests) ONLY to the dedicated Bonus Moodle link.

---

## Part 1: Phase 5 Mandatory Baseline (`P5-01` to `P5-45`)

### 1.1 Shared Foundation, Schema Fixes & Core Wiring (`P5-01` to `P5-06`)
1. **P5-01** — [deployment/schema.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/schema.sql) — Align `BudgetEntry.entryType` (`ALLOCATION`/`EXPENSE`), add `'REVISION_REQUESTED'` to `ClubCharterRequest.status`, add `EventProposal.status` CHECK & Phase 5 indexes.
2. **P5-02** — [deployment/seed.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/seed.sql) — Seed Club Treasurer role + sample Announcements, BudgetEntries, Q&A threads, EventProposal & ClubCharterRequest.
3. **P5-03** — [src/app.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/app.py) — Add `/uploads/banners` dir creation, NFR-4 styled error response (0 stack traces), Gunicorn/Docker host+port support.
4. **P5-04** — [src/models/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/__init__.py) & [src/controllers/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/__init__.py) — Export all 16 Models & register all 10 SDD Controller Blueprints.
5. **P5-05** — [src/controllers/auth_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/auth_controller.py) & [src/services/email_service.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/services/email_service.py) — Add `@require_admin` & `@require_club_treasurer` RBAC decorators + proposal/charter/announcement email helpers.
6. **P5-06** — [src/requirements.txt](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/requirements.txt) — Add `gunicorn`, `pytest-cov`, and `locust` dependencies.

### 1.2 Club Announcements, Budget Ledger, Q&A Forum & Showcase Branding (`FR-13`, `FR-14`, `FR-15` — Track C/Ahmad)
7. **P5-07** — [src/models/announcement.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/announcement.py) — `Announcement` model (`publish`, `pin`, `listByClub` pinned-first, `delete`) *(FR-13)*.
8. **P5-08** — [src/models/budget_entry.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/budget_entry.py) — `BudgetEntry` model (`validate`, `add` with low-balance warning, `listByClub`, derived `getBalance`) *(FR-13)*.
9. **P5-09** — [src/models/question_answer.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/question_answer.py) — `QuestionAnswer` model (`ask`, `answer`, `resolve`/`reopen`, `hide` + `AuditLog`, `listByClub`) *(FR-14, FR-20)*.
10. **P5-10** — [src/models/club.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/club.py) — Extend `Club` with `getBudgetBalance`, `updateShowcase`, `setRecruitment`, `validateBanner` (< 2MB JPG/PNG) & `updateBanner` *(FR-13, FR-15)*.
11. **P5-11** — [src/controllers/content_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/content_controller.py) — `content_bp`: announcements & Q&A endpoints *(FR-13, FR-14)*.
12. **P5-12** — [src/controllers/budget_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/budget_controller.py) — `budget_bp`: Treasurer ledger & officer audit endpoints *(FR-13)*.
13. **P5-13** — [src/controllers/club_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/club_controller.py) — Extend `club_bp` with `/showcase`, `/banner`, and `/recruitment` endpoints *(FR-15)*.
14. **P5-14** — [src/views/club-showcase.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/club-showcase.html) — Banner hero, pinned-first Announcements feed, and interactive Public Q&A Forum *(FR-13, FR-14, FR-15)*.
15. **P5-15** — [src/views/club-portal.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/club-portal.html) — Officer announcements composer, Budget Ledger panel, Q&A reply/resolve queue, Branding & Recruitment settings *(FR-13..16)*.
16. **P5-16** — [src/views/js/club-content.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/club-content.js) — Fetch API wiring for Announcements, Q&A, Budget Ledger & Showcase Branding *(FR-13..15)*.
17. **P5-17** — [tests/test_club_content_budget_branding.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_club_content_budget_branding.py) — Pytest unit/API suite covering FR-13, FR-14 & FR-15.

### 1.3 Event Proposals, Venue Conflict Engine & Club Charter Portal (`FR-16`, `FR-18` — Track B/Abdelrahman)
18. **P5-18** — [src/models/venue.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/venue.py) — Extend `Venue` with `isAvailable()` (events + pending holds) & `suggestOpenSlots()` *(FR-16, NFR-5)*.
19. **P5-19** — [src/models/event_proposal.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event_proposal.py) — `EventProposal` model (`submit` with atomic `BEGIN IMMEDIATE` provisional hold, `withdraw`, `listByClub`, `approve`, `reject`) *(FR-16, FR-17)*.
20. **P5-20** — [src/models/club_charter_request.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/club_charter_request.py) — `ClubCharterRequest` model (`checkNameAvailable`, `submit`, `resubmit`, atomic `approve` -> Club `CLOSED` + founder `President`, `requestRevision`, `reject`) *(FR-18, FR-19)*.
21. **P5-21** — [src/controllers/proposal_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/proposal_controller.py) — `proposal_bp`: venues, live conflict check, submit, list & withdraw *(FR-16)*.
22. **P5-22** — [src/controllers/charter_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/charter_controller.py) — `charter_bp`: live name check, submit charter, list mine & resubmit revision *(FR-18)*.
23. **P5-23** — [src/views/proposals.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/proposals.html) — Officer Event Proposal submission & live Venue Conflict Checker page *(FR-16)*.
24. **P5-24** — [src/views/js/proposals.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/proposals.js) — Fetch API wiring for `proposals.html` *(FR-16)*.
25. **P5-25** — [src/views/charter.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/charter.html) — Student "Found a Club" Charter Application portal *(FR-18)*.
26. **P5-26** — [src/views/js/charter.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/charter.js) — Fetch API wiring for `charter.html` *(FR-18)*.
27. **P5-27** — [src/views/clubs.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/clubs.html) & [src/views/js/api-client.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/api-client.js) — Add "Found a Club" CTA & role-aware Admin/Charter nav links *(FR-18, FR-20)*.
28. **P5-28** — [tests/test_proposals_and_charters.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_proposals_and_charters.py) — Pytest unit/API suite covering FR-16 (incl. simultaneous venue lock race) & FR-18.

### 1.4 Admin Governance Console (`FR-17`, `FR-19`, `FR-20` — Track A/Omar)
29. **P5-29** — [src/models/website_admin.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/website_admin.py) — `WebsiteAdmin` model (`getByUserId`, `listAll`, `isLastActiveAdmin`, `deactivate` enforcing Minimum 1 Active Admin Invariant) *(FR-20)*.
30. **P5-30** — [src/models/event.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event.py) — Extend `Event` with `createFromProposal()`, `createOfficial()` (`club_id=NULL`), and `cancel()` (with registered + bookmarked alert emails) *(FR-17, FR-20)*.
31. **P5-31** — [src/models/audit_log.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/audit_log.py) — Expand `SUPPORTED_ACTION_TYPES` for Phase 5 governance actions & add `listRecent()` *(FR-17, FR-19, FR-20)*.
32. **P5-32** — [src/controllers/admin_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/admin_controller.py) — `admin_bp` (`@require_admin`): proposal approve/reject, event cancel, charter approve/revision/reject, official event publish, Q&A hide, admin deactivate guard, audit log viewer *(FR-17, FR-19, FR-20)*.
33. **P5-33** — [src/views/admin.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/admin.html) — 5-tab Admin Governance Console UI *(FR-17, FR-19, FR-20)*.
34. **P5-34** — [src/views/js/admin.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/admin.js) — Fetch API wiring for all 5 tabs of `admin.html` *(FR-17, FR-19, FR-20)*.
35. **P5-35** — [tests/test_admin_governance.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_admin_governance.py) — Pytest unit/API suite covering FR-17, FR-19 (atomic activation + rollback) & FR-20 (official events, moderation, min-1-admin guard).

### 1.5 Docker Containerization, CI/CD, NFR Verification & Final Report (`P5-36` to `P5-45`)
36. **P5-36** — [Dockerfile](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/Dockerfile) — Production Python 3.11-slim Docker image with Gunicorn & `/api/health` HEALTHCHECK.
37. **P5-37** — [.dockerignore](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/.dockerignore) & [docker-compose.yml](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docker-compose.yml) — Clean Docker build context & compose runner for local/NFR-4 testing.
38. **P5-38** — [.github/workflows/ci.yml](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/.github/workflows/ci.yml) — GitHub Actions CI/CD running `pytest` + Docker build & `/api/health` smoke check on every `push` & `pull_request`.
39. **P5-39** — [tests/nfr/locustfile.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/nfr/locustfile.py) — **NFR-1 Performance**: 200 concurrent users load test (p95 < 2.0s, p99 < 3.0s, 0% dropped).
40. **P5-40** — [tests/nfr/test_nfr_security.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/nfr/test_nfr_security.py) — **NFR-2 Security**: Argon2id, lockout, RBAC isolation, SQLi & upload sanitization audit.
41. **P5-41** — [tests/nfr/test_nfr_concurrency.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/nfr/test_nfr_concurrency.py) — **NFR-5 Concurrency**: 50 simultaneous last-seat bookings (1 pass / 49 409) + concurrent proposal & membership locks.
42. **P5-42** — [tests/nfr/test_nfr_reliability.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/nfr/test_nfr_reliability.py) & [tests/nfr/NFR3_Accessibility_Checklist.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/nfr/NFR3_Accessibility_Checklist.md) — **NFR-4 Reliability** (< 5s recovery, 0 stack traces) & **NFR-3 Usability/Accessibility** (Lighthouse >= 90, 360px, 5-student < 60s log).
43. **P5-43** — [deployment/setup_instructions.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/setup_instructions.md) — Complete local, Docker & test runbook.
44. **P5-44** — [README.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/README.md) — Finalize team roster, setup/Docker instructions & `docs/` links.
45. **P5-45** — [docs/Phase5_FinalReport_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Phase5_FinalReport_Template.md) — 5–8 page Final Project Report template -> `CSAI203_FinalReport_Team17_202400725.pdf`.

---

## Part 2: Optional Bonus Opportunities (Separable Modules — Up to +5.0 Grades)

> Each Bonus block below is **100% self-contained** with its own prefix and dedicated `bonus/*` Git branch. If the team decides to skip any Bonus module, simply skip its branch & placeholders without affecting Phase 5 or other Bonus modules.

### Bonus 1A: Project-Wide Modularization with Flask Blueprints (+0.5 Grade)
- **Dedicated Branch:** `bonus/blueprints-app-factory`
- **B1A-01** — [src/controllers/system_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/system_controller.py), [src/controllers/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/__init__.py) & [src/app.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/app.py) — Extract `/api/health`, `/uploads/*`, `/favicon.ico`, and `/` routes into a dedicated `system_bp` Blueprint so `src/app.py` has zero inline routes and all 11+ domain modules use modular Flask Blueprints. (`✅`)

### Bonus 1B: Application Factory Pattern `create_app(config_name)` (+1.0 Grade)
- **Dedicated Branch:** `bonus/blueprints-app-factory`
- **B1B-01** — [src/extensions.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/extensions.py), [src/app.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/app.py) & [src/config.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/config.py) — Refactor `create_app(config_name=None)` accepting `"development"`, `"testing"`, and `"production"` (defaulting from `FLASK_ENV` / `"development"`), initializing all extensions cleanly via `src/extensions.py` with zero global mutable state. (`✅`)

### Bonus 1C: Repository Pattern for Data Access (+1.0 Grade)
- **Dedicated Branch:** `bonus/repository-pattern`
- **B1C-01** — [src/repositories/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/repositories/__init__.py) & [src/repositories/base_repository.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/repositories/base_repository.py) — Abstract `BaseRepository` encapsulating SQLite queries, row mapping, and transactions. (`✅`)
- **B1C-02** — [src/repositories/identity_repository.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/repositories/identity_repository.py) — `UserRepository`, `StudentRepository`, `WebsiteAdminRepository`, `PasswordResetTokenRepository`, `AuditLogRepository`. (`✅`)
- **B1C-03** — [src/repositories/event_repository.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/repositories/event_repository.py) — `VenueRepository`, `EventRepository`, `EventRegistrationRepository`, `BookmarkRepository`, `EventProposalRepository`.
- **B1C-04** — [src/repositories/club_repository.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/repositories/club_repository.py) — `ClubRepository`, `MembershipRepository`, `AnnouncementRepository`, `BudgetRepository`, `QuestionAnswerRepository`, `ClubCharterRepository`.

### Bonus 1D: Singleton, Adapter & Strategy Design Patterns (+0.5 Grade — Need >= 2)
- **Dedicated Branch:** `bonus/design-patterns`
- **B1D-00** — [src/patterns/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/patterns/__init__.py) — Patterns package exports. (`✅`)
- **B1D-01** — [src/patterns/db_manager.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/patterns/db_manager.py) — **Singleton Pattern**: Thread-safe `DatabaseManager` managing SQLite connection policy & `BEGIN IMMEDIATE` transactions. (`✅`)
- **B1D-02** — [src/patterns/notification_adapter.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/patterns/notification_adapter.py) — **Adapter Pattern**: `NotificationAdapter` interface with `SMTPNotificationAdapter` & `MockNotificationAdapter` injected into `EmailService`. (`✅`)
- **B1D-03** — [src/patterns/strategies.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/patterns/strategies.py) — **Strategy Pattern**: Interchangeable `VenueSlotStrategy` (FR-16) and `EventRecommendationStrategy` (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`).

---

### Bonus 2: Requirements Evolution & Change Management (+1.0 Grade) — `[PROPOSED FR-21..FR-25 — CONFIRM OR REPLACE]`
- **Dedicated Branch:** `bonus/req-evolution`
- **Deliverables Required:** 5 new FRs (total 25) in `CSAI203_SRS_v2_Team17_202400725.pdf` (+ 2 new Use Case Diagrams + IEEE UC descriptions), `CSAI203_Design_v2_Team17_202400725.pdf` (updated Class Diagram + >= 1 new Sequence Diagram reflecting Bonus 1A–1D + FR-21..25), Flask implementation, and >= 4 new pytest unit tests.

#### Proposed 5 New Functional Requirements (Review, Confirm, or Swap Any Row!)

| ID | Proposed Feature Name | Summary & Why It Fits Zewail Pulse | Suggested Owner |
| :--- | :--- | :--- | :--- |
| **FR-21** | **Event Waitlist & Automatic Seat Promotion** | Students join a FIFO waitlist on full events; when a registered attendee withdraws, the #1 waitlisted student is atomically promoted to `REGISTERED` with a digital ticket & email alert. *(Great Showcase for Repository + Singleton + Adapter Sequence Diagram!)* | Abdelrahman |
| **FR-22** | **Post-Event Attendee Ratings & Feedback Reviews** | Checked-in / registered attendees submit a single 1–5 star rating & review (<= 500 chars); event showcases dynamically derive average rating & star distribution. | Ahmad |
| **FR-23** | **Edit & Resubmit Event Proposals** | Officers edit a `PENDING` proposal or edit & resubmit a `REJECTED`/`WITHDRAWN` proposal in place (`proposals.html`), re-running the venue conflict check with `exclude_proposal_id`, resetting status to `PENDING`, and clearing stale admin feedback without retyping from scratch. *(Mirrors Abdelrahman's `ClubCharterRequest.resubmit()`!)* | Abdelrahman |
| **FR-24** | **Club Budget Category Analytics & Low-Balance Threshold Alerts** | Extends FR-13 `BudgetEntry` with spending categories (`Equipment`, `Catering`, `Venue`, `Marketing`, `Operations`, `Other`) and a treasurer-configured minimum balance warning threshold. | Ahmad |
| **FR-25** | **Personalized Event Recommendations (Strategy-Powered)** | Dashboard "Recommended For You" widget backed directly by Bonus 1D's **Strategy Pattern** (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`), switchable at runtime via query param. | Omar (`✅`) |

> *Want to swap any of FR-21..FR-25 for another idea (e.g., Club Event Gallery, Student Activity Transcript PDF, Recurring Events, Event Co-Hosting, or Tag Subscriptions)? Just replace the row above and update `B2-01`..`B2-06` before coding!*

#### Bonus 2 Placeholders (`B2-01` to `B2-06`)
- **B2-01** — [deployment/schema_v2_evolution.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/schema_v2_evolution.sql) — Additive schema for `EventWaitlist`, `EventFeedback`, `BudgetEntry.spendingCategory` & `Club.budgetAlertThreshold`.
- **B2-02** — [src/models/event_waitlist.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event_waitlist.py) & [src/models/event_feedback.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event_feedback.py) — Models for FR-21 & FR-22.
- **B2-03** — [src/controllers/evolution_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/evolution_controller.py) — `evolution_bp` endpoints for FR-21..FR-25.
- **B2-04** — [src/views/js/evolution.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/evolution.js) + comment slots in `event-details.html`, `proposals.html`, `dashboard.html`, `club-portal.html` — Frontend UI wiring for FR-21..FR-25.
- **B2-05** — [tests/test_bonus_req_evolution.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_bonus_req_evolution.py) — 10 automated pytest tests (exceeding the >= 4 requirement) covering FR-21..FR-25.
- **B2-06** — [docs/Bonus_SRS_v2_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Bonus_SRS_v2_Template.md) & [docs/Bonus_Design_v2_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Bonus_Design_v2_Template.md) — Templates for `CSAI203_SRS_v2_Team17_202400725.pdf` & `CSAI203_Design_v2_Team17_202400725.pdf` (`B2-06b✅`).

---

### Bonus 3: Flask `app.test_client()` Integration Suite & >= 80% Coverage (+1.0 Grade)
- **Dedicated Branch:** `bonus/integration-coverage`
- **B3-01** — [tests/test_integration_e2e.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_integration_e2e.py) — End-to-end multi-step HTTP route integration journeys via `app.test_client()`.
- **B3-02** — [.coveragerc](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/.coveragerc) & [.github/workflows/ci.yml](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/.github/workflows/ci.yml) — Configure `pytest --cov=src/controllers --cov=src/repositories --cov-fail-under=80` in GitHub Actions and capture screenshot evidence for the Bonus Report. (`✅`)

### Bonus Submission Report (Required If Claiming ANY Bonus Item)
- **B0-01** — [docs/Bonus_Report_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Bonus_Report_Template.md) — Standalone Bonus Report (`CSAI203_BonusReport_Team17_202400725.pdf`) for `CSAI203_Bonus_Team17_202400725.zip`.

---

## Part 3: 3-Person Vertical Workload Split (Phase 5 + Bonus)

### 1. Omar Ashraf (`202400725`) — Admin Governance, DevOps/CI & App Factory/Patterns
- **Phase 5 Baseline Branch:** `feature/p5-admin-governance-devops` *(keep after PR merge)*
  - **FRs Owned (3):** **FR-17** (Proposal Review & Emergency Cancellation), **FR-19** (Charter Review & Atomic Activation), **FR-20** (Official Events, Q&A Moderation & Min-1-Admin Guard).
  - **Shared & DevOps:** Schema fixes, seed updates, app/blueprint registry, RBAC decorators, `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `.github/workflows/ci.yml`, root `README.md`.
  - **Placeholders:** `P5-01✅`, `P5-02✅`, `P5-03✅`, `P5-04✅`, `P5-05✅`, `P5-06✅`, `P5-29✅`, `P5-30✅`, `P5-31✅`, `P5-32✅`, `P5-33✅`, `P5-34✅`, `P5-35✅`, `P5-36✅`, `P5-37✅`, `P5-38✅`, `P5-44✅`.
- **Bonus Branches & Ownership:**
  - `bonus/blueprints-app-factory`: **1A** (`B1A-01✅`) & **1B** (`B1B-01✅` `src/extensions.py` + `create_app(config_name)`).
  - `bonus/repository-pattern`: `B1C-01✅` (`BaseRepository`) & `B1C-02✅` (`identity_repository.py`).
  - `bonus/design-patterns`: `B1D-01✅` (Singleton `DatabaseManager`) & `B1D-02✅` (Adapter `NotificationAdapter`).
  - `bonus/req-evolution`: Proposed **FR-25✅** (Recommendations) + `Bonus_Design_v2` UML diagrams (`B2-06b✅`).
  - `bonus/integration-coverage`: `.coveragerc` + CI `pytest-cov >= 80%` gate (`B3-02✅`) + Auth/Admin E2E tests (`B3-01✅`).

### 2. Abdelrahman Rabee (`202400911`) — Event Proposals, Venue Conflict Engine, Charters & Load/Concurrency NFRs
- **Phase 5 Baseline Branch:** `feature/p5-proposals-charters-nfr` *(keep after PR merge)*
  - **FRs Owned (2 heavy algorithmic/transactional FRs):** **FR-16** (Event Proposals + Real-Time Venue Conflict Engine & Provisional Holds), **FR-18** (Club Charter Application Portal & Uniqueness Engine).
  - **NFRs & Docs:** **NFR-1** Performance (`locustfile.py` 200 users), **NFR-5** Concurrency (`test_nfr_concurrency.py` 50-thread last-seat + proposal/review locks), `deployment/setup_instructions.md`.
  - **Placeholders:** `P5-18`, `P5-19`, `P5-20`, `P5-21`, `P5-22`, `P5-23`, `P5-24`, `P5-25`, `P5-26`, `P5-27`, `P5-28`, `P5-39`, `P5-41`, `P5-43`.
- **Bonus Branches & Ownership:**
  - `bonus/repository-pattern`: `B1C-03` (`event_repository.py`).
  - `bonus/design-patterns`: `B1D-03` (Strategy Pattern: `VenueSlotStrategy` & `EventRecommendationStrategy`).
  - `bonus/req-evolution`: Proposed **FR-21** (Waitlist & Auto-Promotion), **FR-23** (Edit & Resubmit Event Proposals), `schema_v2_evolution.sql`, `Bonus_SRS_v2` (`B2-06a`).
  - `bonus/integration-coverage`: Event/Proposal/Charter E2E integration tests (`B3-01`).

### 3. Ahmad Magdy (`202400517`) — Club Content, Budget Ledger, Q&A, Branding, Security/Recovery/A11y NFRs & Final Report
- **Phase 5 Baseline Branch:** `feature/p5-club-content-budget-branding` *(keep after PR merge)*
  - **FRs Owned (3):** **FR-13** (Announcements + Pinning & Itemized Club Budget Ledger), **FR-14** (Interactive Club Q&A Forum & Thread Resolution), **FR-15** (Club Showcase Branding, Banner Upload & Recruitment Toggle).
  - **NFRs & Report:** **NFR-2** Security (`test_nfr_security.py`), **NFR-4** Reliability (`test_nfr_reliability.py`), **NFR-3** Usability/Accessibility checklist, and `docs/Phase5_FinalReport_Template.md`.
  - **Placeholders:** `P5-07`, `P5-08`, `P5-09`, `P5-10`, `P5-11`, `P5-12`, `P5-13`, `P5-14`, `P5-15`, `P5-16`, `P5-17`, `P5-40`, `P5-42`, `P5-45`.
- **Bonus Branches & Ownership:**
  - `bonus/repository-pattern`: `B1C-04` (`club_repository.py`).
  - `bonus/req-evolution`: Proposed **FR-22** (Post-Event Ratings & Feedback), **FR-24** (Budget Category Analytics & Threshold Alerts), `Bonus_Report_Template` (`B0-01`).
  - `bonus/integration-coverage`: Club/Content/Budget E2E integration tests (`B3-01`).

---

## Part 4: Recommended Execution Order & Packaging Checklist

1. **Stage 1 — Phase 5 Shared Foundation on `main`:**
   - Omar merges `P5-01`..`P5-06` (schema fixes, seed Treasurer/Phase 5 rows, RBAC decorators, email helpers) so all 3 Phase 5 feature branches start from the exact same foundation.
2. **Stage 2 — Parallel Phase 5 Verticals (3 Feature Branches):**
   - Ahmad builds `P5-07`..`P5-17` + `P5-40`/`P5-42` on `feature/p5-club-content-budget-branding`.
   - Abdelrahman builds `P5-18`..`P5-28` + `P5-39`/`P5-41`/`P5-43` on `feature/p5-proposals-charters-nfr`.
   - Omar builds `P5-29`..`P5-38` + `P5-44` on `feature/p5-admin-governance-devops`.
   - Open descriptive Pull Requests into `main`, verify green GitHub Actions CI (`pytest` + `docker build` + `/api/health`), merge cleanly, and **DO NOT DELETE** any branches.
   - Finalize `CSAI203_FinalReport_Team17_202400725.pdf` (`P5-45`).
3. **Stage 3 — Dedicated Bonus Branches (In Order, Skipping Any Unwanted Module):**
   - Branch 1: `bonus/blueprints-app-factory` (Bonus 1A + 1B) -> PR into `main` (keep branch).
   - Branch 2: `bonus/repository-pattern` (Bonus 1C) -> PR into `main` (keep branch).
   - Branch 3: `bonus/design-patterns` (Bonus 1D) -> PR into `main` (keep branch).
   - Branch 4: `bonus/req-evolution` (Bonus 2: confirmed FR-21..25 + `SRS_v2` + `Design_v2`) -> PR into `main` (keep branch).
   - Branch 5: `bonus/integration-coverage` (Bonus 3: `test_integration_e2e.py` + `pytest-cov >= 80%` CI gate) -> PR into `main` (keep branch).
   - Finalize `CSAI203_BonusReport_Team17_202400725.pdf` (`B0-01`) with updated UML diagrams & CI coverage screenshot.
4. **Stage 4 — Two Separate Moodle Submissions:**
   - **Phase 5 Moodle Assignment:** Upload `Team17_Phase5.zip` containing `CSAI203_FinalReport_Team17_202400725.pdf` + complete source code, `Dockerfile`, `.github/workflows/`, `tests/`, `deployment/` (**EXCLUDING** `BonusReport`, `SRS_v2`, `Design_v2`).
   - **Dedicated Bonus Moodle Assignment:** Upload `CSAI203_Bonus_Team17_202400725.zip` containing `CSAI203_BonusReport_Team17_202400725.pdf`, `CSAI203_SRS_v2_Team17_202400725.pdf`, `CSAI203_Design_v2_Team17_202400725.pdf`, and the complete bonus-integrated codebase & `tests/` matching `main`.
5. **Stage 5 — Oral Defense Preparation:**
   - Every member reviews all Phase 5 features AND every claimed Bonus pattern/diagram (per Spec p. 10, any member can be questioned on any part of the bonus!).
