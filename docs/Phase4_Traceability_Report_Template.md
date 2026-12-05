<!-- =========================================================================
Zewail Pulse — Phase 4 Structured Traceability Report
Reference: Course Project Phase 4 Deliverables (Page 6)
========================================================================= -->

<!-- [PH-71] Phase 4 Traceability Report & GitHub Audit Evidence Outline -->

# Zewail Pulse — Phase 4 Traceability & Audit Report

**Course:** CSAI 203 — Software Engineering  
**Project:** Zewail Pulse (Campus Event & Student Club Hub)  
**Target Deliverable Filename:** `CSAI203_Phase4_Team17_202400725.pdf`  
**Team 17 Members:**
- **Omar Ashraf** (`202400725`) — Track A: Identity, Security, Profile, Dashboard & App Shell (`FR-01`–`FR-04`)
- **Abdelrahman Rabee** (`202400911`) — Track B: Event Discovery, Capacity, Tickets, Attendance & Reminders (`FR-05`–`FR-08`)
- **Ahmad Magdy** (`202400517`) — Track C: Club Directory, Membership Queue, Offboarding & Report (`FR-09`–`FR-12`)

---

## 1. Phase 4 Prototype Overview

The Phase 4 prototype delivers **12 of 20 SRS Functional Requirements (60%)** as vertical slices across SQLite schema/seed, MVC Models & Services, Flask REST Controllers, Tailwind + Vanilla JS Views, and automated `pytest` verification.

- **Completed in Phase 4 (`FR-01`–`FR-12`):** Institutional student registration & Argon2id authentication (`FR-01`, `FR-02`), student profile & avatar uploads (`FR-03`), student dashboard & Fast Pass aggregation (`FR-04`), event discovery & derived capacity (`FR-05`, `FR-06`), atomic seat booking, ticket codes & attendance check-in (`FR-07`), bookmarks & 24h reminders (`FR-08`), club directory & showcase (`FR-09`), open vs. application-based club joining (`FR-10`), atomic officer review queue (`FR-11`), and member departure, offboarding & leadership handover (`FR-12`).
- **Scheduled for Phase 5 (`FR-13`–`FR-20`):** Club announcements & budget ledger (`FR-13`), internal Q&A forum (`FR-14`), club branding/settings (`FR-15`), event proposals & venue conflict engine (`FR-16`), admin proposal/charter review (`FR-17`, `FR-18`), governance & moderation (`FR-19`, `FR-20`), Dockerfile, GitHub Actions CI/CD, and full NFR verification.

---

## 2. Requirements Traceability Matrix

| FR | Requirement Summary | Model / Service | Controller | View (HTML / JS) | Verification (`pytest`) |
|---|---|---|---|---|---|
| **FR-01** | Institutional student registration & instant activation | `src/models/user.py`, `src/models/student.py` | `src/controllers/auth_controller.py` | `src/views/login.html`, `src/views/index.html`, `src/views/js/auth.js` | `tests/test_auth.py` |
| **FR-02** | Login, 15-min lockout after 5 failures, logout & 1h single-use password reset | `src/models/user.py`, `src/models/password_reset_token.py`, `src/models/audit_log.py`, `src/services/email_service.py` | `src/controllers/auth_controller.py` | `src/views/login.html`, `src/views/js/auth.js` | `tests/test_auth.py` |
| **FR-03** | Student profile editing & `< 2MB` JPG/PNG avatar upload | `src/models/student.py` | `src/controllers/student_controller.py` | `src/views/profile.html`, `src/views/js/profile.js` | `tests/test_student_profile_dashboard.py` |
| **FR-04** | Student dashboard KPIs, schedule timeline, Fast Pass & badge clearing | `src/models/student.py` | `src/controllers/student_controller.py` | `src/views/dashboard.html`, `src/views/js/dashboard.js` | `tests/test_student_profile_dashboard.py` |
| **FR-05** | Event board search, multi-tag filters & calendar view | `src/models/event.py`, `src/models/venue.py` | `src/controllers/event_controller.py` | `src/views/events.html`, `src/views/js/events.js` | `tests/test_events_and_tickets.py` |
| **FR-06** | Event showcase & derived available capacity | `src/models/event.py`, `src/models/venue.py` | `src/controllers/event_controller.py` | `src/views/event-details.html`, `src/views/js/events.js` | `tests/test_events_and_tickets.py` |
| **FR-07** | Atomic `BEGIN IMMEDIATE` seat booking, `ZP-*` tickets, withdrawal & officer check-in | `src/models/event_registration.py` | `src/controllers/event_controller.py` | `src/views/event-details.html`, `src/views/js/events.js` | `tests/test_events_and_tickets.py` |
| **FR-08** | Event bookmarks & deduplicated 24h email reminders | `src/models/bookmark.py`, `src/services/scheduler.py` | `src/controllers/event_controller.py` | `src/views/event-details.html`, `src/views/js/events.js` | `tests/test_events_and_tickets.py` |
| **FR-09** | Club directory search/filtering & public showcase | `src/models/club.py` | `src/controllers/club_controller.py` | `src/views/clubs.html`, `src/views/club-showcase.html`, `src/views/js/clubs.js` | `tests/test_clubs_and_memberships.py` |
| **FR-10** | Open auto-admission vs. `BY_APPLICATION` pending queue & duplicate guard | `src/models/membership.py`, `src/models/club.py` | `src/controllers/membership_controller.py` | `src/views/club-showcase.html`, `src/views/js/clubs.js` | `tests/test_clubs_and_memberships.py` |
| **FR-11** | Officer review queue & atomic decision locking (`409` on race) | `src/models/membership.py`, `src/services/email_service.py` | `src/controllers/membership_controller.py` | `src/views/club-portal.html`, `src/views/js/clubs.js` | `tests/test_clubs_and_memberships.py` |
| **FR-12** | Member voluntary leave, sole-officer guard, offboarding & leadership handover | `src/models/membership.py`, `src/models/audit_log.py` | `src/controllers/membership_controller.py` | `src/views/club-portal.html`, `src/views/js/clubs.js` | `tests/test_clubs_and_memberships.py` |

---

## 3. MVC Architecture Verification

- **Database & Transactions (`deployment/schema.sql`, `deployment/seed.sql`, `src/db.py`):** All SQLite connections enforce `PRAGMA foreign_keys = ON`, WAL mode, and `BEGIN IMMEDIATE` write transactions (`write_transaction()`) for concurrent seat booking (`FR-07`) and membership review locking (`FR-11`).
- **Models (`src/models/`):** Encapsulate all `sqlite3` queries, domain validation, Argon2id hashing, and audit logging.
- **Controllers (`src/controllers/`):** Registered via `register_blueprints(app)` (`auth`, `students`, `events`, `clubs`, `memberships`); handle HTTP parsing, session/RBAC decorators (`@require_student`, `@require_club_officer`), and JSON status mapping without raw SQL.
- **Views (`src/views/`):** Static HTML5 + Tailwind CSS pages communicating exclusively with `/api/*` endpoints via `apiRequest()` in `src/views/js/api-client.js`.

---

## 4. Team Vertical Workload & Git Branch Audit

Per the Branch Retention Policy, all feature branches are preserved alongside `main`:
- `main` — Integrated Phase 4 prototype combining Tracks A, B, and C.
- `Track-A--Identity,-Security,-Profile,-Dashboard-&-App-Shell` — Track A (`PH-01`, `PH-04`, `PH-06`, `PH-08`–`PH-41`).
- `origin/main` (Track B) — Track B (`PH-03`, `PH-05`, `PH-07`, `PH-42`–`PH-56`).
- `clubs-memberships-handover` — Track C (`PH-02`, `PH-57`–`PH-71`).
