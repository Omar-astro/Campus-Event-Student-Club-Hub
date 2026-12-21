<!-- =========================================================================
[B0-01] BONUS SUBMISSION ONLY — Standalone Bonus Report (Finalized Markdown)
Target Export Filename: CSAI203_BonusReport_Team17_202400725.pdf
Dedicated Moodle ZIP:   CSAI203_Bonus_Team17_202400725.zip
WARNING — SUBMISSION SEPARATION RULE (Course Project Spec p. 9):
Do NOT include this report, SRS v2, or Design v2 inside the Phase 5 Moodle ZIP!
Submit ONLY through the dedicated Moodle Bonus assignment link.
========================================================================= -->

# Zewail Pulse — CSAI 203 Bonus Report

- **Institution:** Zewail City of Science, Technology and Innovation — University of Science and Technology (School of CSAI)
- **Course:** CSAI 203 — Introduction to Software Engineering (Fall 2026)
- **Team 17:** Omar Ashraf (`202400725` — Representative), Abdelrahman Rabee (`202400911`), Ahmad Magdy (`202400517`)
- **Representative Contact:** `s-omar.ashraf@zewailcity.edu.eg`
- **Repository:** `https://github.com/Omar-astro/Campus-Event-Student-Club-Hub` (`main` @ `2b88db1`, GitHub Actions Run `#23` green)

---

## 1. Claimed Bonus Checklist

| Bonus Item | Max Grade | Claimed? | Dedicated GitHub Branch (Preserved) | Key Files / Evidence |
| :--- | :---: | :---: | :--- | :--- |
| **1A.** Flask Blueprints Modularization | 0.5 | **YES** | `Bonus-Omar-work` | `src/controllers/system_controller.py`, `src/controllers/__init__.py`, `src/app.py` (12 Blueprints, 0 inline routes) |
| **1B.** Application Factory (`create_app(config_name)`) | 1.0 | **YES** | `Bonus-Omar-work` | `src/app.py`, `src/extensions.py`, `src/config.py` (`development`, `testing`, `production`, isolated test DBs) |
| **1C.** Repository Pattern for Data Access | 1.0 | **YES** | `Bonus-Omar-work`, `ahmad-bonus`, `bonus/abdo-bonus` | `src/repositories/{base,identity,club,event}_repository.py` + refactored domain models |
| **1D.** Two+ Patterns (Singleton, Adapter, Strategy) | 0.5 | **YES** | `Bonus-Omar-work`, `bonus/abdo-bonus` | `src/patterns/{db_manager,notification_adapter,strategies}.py` (all 3 implemented!) |
| **2.** Requirements Evolution (SRS v2 + Design v2 + 5 FRs + 4+ Tests) | 1.0 | **YES** | `Bonus-Omar-work`, `ahmad-bonus`, `bonus/abdo-bonus` | `CSAI203_SRS_v2_*`, `CSAI203_Design_v2_*`, `evolution_controller.py`, `proposal_controller.py`, `club_controller.py`, `tests/test_bonus_req_evolution.py` |
| **3.** Flask `test_client()` Integration Suite & >= 80% Coverage | 1.0 | **YES** | `Bonus-Omar-work`, `ahmad-bonus`, `bonus/abdo-bonus` | `tests/test_integration_e2e.py` (6 journeys), `.coveragerc`, `.github/workflows/ci.yml` (**85.00%** verified in CI Run `#23`) |
| **Total Claimed** | **5.0** | **5.0 / 5.0** | All merged via `--no-ff` & retained | **128 passed**, **85.00% coverage**, Docker + CI green |

---

## 2. Architectural Justification & Design Trade-Offs (Bonus 1A–1D)

### 2.1 Project-Wide Modularization with Flask Blueprints (Bonus 1A)
- **Implementation:** Extracted the last 4 inline `@app.route(...)` handlers (`/api/health`, `/uploads/<path:filename>`, `/favicon.ico`, `/`) out of `src/app.py` into `system_bp` (`src/controllers/system_controller.py`) and added `evolution_bp` (`src/controllers/evolution_controller.py`), bringing Zewail Pulse to **12 domain-scoped Flask Blueprints** dynamically registered in `src/controllers/__init__.py` (`auth`, `students`, `events`, `clubs`, `memberships`, `content`, `budget`, `proposals`, `charters`, `admin`, `system`, `evolution`) with **zero inline routes** left in `src/app.py`.
- **Benefits:** Clean domain ownership across the 3-person team, consistent URL prefixes (`/api/auth`, `/api/admin`, `/api/clubs`, etc.), isolated testing per controller, and zero merge collisions on a monolithic route file.
- **Trade-Offs:** Requires explicit blueprint registration order and `current_app` usage instead of referencing a module-level `app` object; also requires monkeypatch awareness for legacy health-check tests (`_resolve_db_connector()`).

### 2.2 Application Factory Pattern — `create_app(config_name)` (Bonus 1B)
- **Implementation:** Refactored `src/app.py` to expose `create_app(config_name=None)` backed by strict environment resolution in `src/config.py` (`get_config()` validates `"development"`, `"testing"`, `"production"` and raises `ValueError` on unknown names; `build_isolated_testing_config()` provisions a unique `tempfile.mkdtemp()` SQLite DB & upload directory per test app) and lazy extension initialization in `src/extensions.py` (`cors = CORS()` bound via `cors.init_app(app, ...)`, with per-app `db_manager`, `notification_adapter`, and `scheduler` stored in `app.extensions["zewail_pulse"]`).
- **Benefits:** Eliminates global mutable app state, enables multiple independent `create_app("testing")` instances to run side-by-side without DB cross-contamination, and allows Gunicorn (`src.app:create_app()`) to switch seamlessly to `ProductionConfig` via `FLASK_ENV=production`.
- **Trade-Offs:** Requires Flask application context discipline (`with app.app_context():`) whenever helpers read `current_app.config`, and adds minor config-resolution indirection compared to a single global `app = Flask(__name__)`.

### 2.3 Repository Pattern for Data Access (Bonus 1C)
- **Implementation:** Introduced `src/repositories/` anchored by abstract `BaseRepository(ABC)` (`base_repository.py`) providing `fetch_one()`, `fetch_all()`, `execute()`, `transaction()` (`BEGIN IMMEDIATE`), HTTP-agnostic exceptions (`NotFoundError`, `ConflictError`, `InvariantViolationError`), and dependency-injected `db_manager`. Implemented 3 domain repository modules covering all 17 persistence tables:
  - **Identity (`identity_repository.py`):** `UserRepository`, `StudentRepository`, `WebsiteAdminRepository`, `PasswordResetTokenRepository`, `AuditLogRepository`
  - **Club (`club_repository.py`):** `ClubRepository`, `MembershipRepository`, `AnnouncementRepository`, `BudgetRepository`, `QuestionAnswerRepository`, `ClubCharterRepository`
  - **Event (`event_repository.py`):** `VenueRepository`, `EventRepository`, `EventRegistrationRepository`, `EventWaitlistRepository`, `BookmarkRepository`, `EventProposalRepository`
- **Benefits:** Completely decouples Controllers and Domain Models from raw SQLite SQL, centralizes `BEGIN IMMEDIATE` transaction safety, and makes persistence unit-testable with in-memory or custom `db_manager` doubles.
- **Trade-Offs:** Adds an additional translation layer between Models and SQLite rows (extra boilerplate and files to maintain for simple CRUD queries).

### 2.4 Singleton, Adapter & Strategy Design Patterns (Bonus 1D — All 3 Implemented)
1. **Singleton Pattern — `DatabaseManager` (`src/patterns/db_manager.py`):**
   - **Implementation:** Double-checked locking thread-safe Singleton (`__new__` guarded by `threading.Lock`) with `get_instance()`, `reset_instance()`, `configure()`, `resolve_db_path()`, `get_connection()` (enforcing `PRAGMA foreign_keys = ON` and `sqlite3.Row`), and `write_transaction()` (`BEGIN IMMEDIATE`). Injected by default into `BaseRepository` and `app.extensions["zewail_pulse"]["db_manager"]`.
   - **Trade-Offs:** Guarantees consistent PRAGMA and timeout policies across the entire process, but requires `has_app_context()` path resolution and `reset_instance()` to avoid state leakage between parallel pytest runs.
2. **Adapter Pattern — `NotificationAdapter` (`src/patterns/notification_adapter.py`):**
   - **Implementation:** Abstract interface `NotificationAdapter(ABC)` (`send(to_email, subject, body)`) implemented by `SMTPNotificationAdapter` (wrapping `smtplib.SMTP` + STARTTLS) and `MockNotificationAdapter` (in-memory `outbox` for testing/offline dev), selected by `build_notification_adapter(config)` and delegated from `EmailService.send_email()`.
   - **Trade-Offs:** Completely decouples `EmailService` and controllers (`auth_controller`, `event_controller`, `admin_controller`) from third-party SMTP mechanics so swapping to SendGrid/Mailtrap requires zero controller changes, at the cost of a small interface/factory hierarchy.
3. **Strategy Pattern — `EventRecommendationStrategy` & `VenueSlotStrategy` (`src/patterns/strategies.py`):**
   - **Implementation:** Two interchangeable policy families:
     - **FR-25 Event Recommendations:** `EventRecommender` switches at runtime between `MajorMatchStrategy`, `ClubAffinityStrategy`, and `PopularityStrategy` via `?strategy=major|club|popularity`.
     - **FR-16 / FR-23 Venue Conflict Suggestions:** `get_venue_slot_strategy()` switches between `EarliestOpenSlotStrategy` (same-day open windows) and `SameTimeNextDaysStrategy` (same time window across the next 14 days).
   - **Trade-Offs:** Follows the Open/Closed Principle — new ranking or slot-finding policies plug in cleanly without growing controller `if/elif` chains — while introducing slightly more classes than a hardcoded function.

---

## 3. Requirements Evolution Summary (Bonus 2 — FR-21 to FR-25)

| FR | Feature | Owner | Key Endpoint(s) & Artifacts |
| :--- | :--- | :--- | :--- |
| **FR-21** | Event Waitlist & Automatic FIFO Seat Promotion | Abdelrahman | `POST/GET/DELETE /api/events/<id>/waitlist` (+ `/waitlist/me`), `EventWaitlist`, atomic promote + `NotificationAdapter` email on withdrawal |
| **FR-22** | Club Member Star Rating | Ahmad | `POST /api/clubs/<id>/rate`, `ClubRating` table, `club-portal.html` picker & `clubs.html` rating badge |
| **FR-23** | Edit & Resubmit Event Proposals + Revision History | Abdelrahman | `PUT /api/clubs/<id>/proposals/<pid>`, `GET .../revisions`, `EventProposalRevision`, `excludeProposalId` conflict check |
| **FR-24** | Club Budget Governance & Over-Budget Warnings | Ahmad | `BudgetRepository` derived balance, `budgetWarning` flag, `club-content.js` over-budget confirmation alert |
| **FR-25** | Strategy-Powered Personalized Event Recommendations | Omar | `GET /api/events/recommendations?strategy=major\|club\|popularity`, `dashboard.html` `#recommendedEventsPanel` widget |

---

## 4. CI/CD Coverage Evidence (Bonus 3 — Verified in GitHub Actions Run `#23`)

- **Command Executed in `.github/workflows/ci.yml`:**
  `python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing --cov-fail-under=80`
- **Observed Result:** **128 passed**, **Total Coverage = `85.00%`** (`>= 80%` threshold passed), Docker image built and verified `/api/health -> 200 connected`.

| Module | Stmts | Miss | Coverage |
| :--- | :---: | :---: | :---: |
| `src/controllers/admin_controller.py` | 213 | 20 | **91%** |
| `src/controllers/auth_controller.py` | 226 | 33 | **85%** |
| `src/controllers/budget_controller.py` | 35 | 4 | **89%** |
| `src/controllers/charter_controller.py` | 61 | 10 | **84%** |
| `src/controllers/club_controller.py` | 86 | 12 | **86%** |
| `src/controllers/content_controller.py` | 102 | 16 | **84%** |
| `src/controllers/event_controller.py` | 185 | 44 | **76%** |
| `src/controllers/evolution_controller.py` | 52 | 2 | **96%** |
| `src/controllers/membership_controller.py` | 76 | 15 | **80%** |
| `src/controllers/proposal_controller.py` | 118 | 21 | **82%** |
| `src/controllers/student_controller.py` | 92 | 12 | **87%** |
| `src/controllers/system_controller.py` | 46 | 4 | **91%** |
| `src/repositories/base_repository.py` | 53 | 3 | **94%** |
| `src/repositories/club_repository.py` | 249 | 58 | **77%** |
| `src/repositories/event_repository.py` | 213 | 21 | **90%** |
| `src/repositories/identity_repository.py` | 180 | 23 | **87%** |
| **TOTAL (`src/controllers` + `src/repositories`)** | **1,987** | **298** | **85.00%** |
