# Zewail Pulse — Phase 4 Placeholder Index & 3-Person Task Split

**Project:** Zewail Pulse (Campus Event & Student Club Hub) — CSAI 203 Phase 4 (Core Functionality Prototype)  
**Scope:** FR-01 through FR-12 (12 of 20 SRS Functional Requirements = 60%, exceeding the 50% / 10-FR minimum; FR-13 through FR-20 are scheduled for Phase 5).  
**Frontend Structure:** Built from the team's `Demo-Club-manager-website` HTML5 + Tailwind CSS layout, with all hardcoded demo data and inline `<script>` JS removed and replaced by numbered placeholders (`PH-28`–`PH-38`, `PH-53`–`PH-55`, `PH-66`–`PH-69`).  
**Note:** Full implementation details live inside each template file's comment block; this index lists only the placeholder numbers and short labels.

---

## Part 1: Master List of All Numbered Placeholders (PH-01 to PH-71)

### Database, Seed & Backend Shell
1. **PH-01** — [deployment/schema.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/schema.sql) — Identity, Student, Admin, ResetToken & AuditLog tables
2. **PH-02** — [deployment/schema.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/schema.sql) — Club, Membership (partial unique index) & community tables
3. **PH-03** — [deployment/schema.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/schema.sql) — Venue, Event, Registration, Bookmark tables & indexes
4. **PH-04** — [deployment/seed.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/seed.sql) — Seed Admin, Students & Club Officers
5. **PH-05** — [deployment/seed.sql](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/seed.sql) — Seed Venues, Clubs, Memberships, Events & Bookmarks
6. **PH-06** — [deployment/.env.example](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/.env.example) — Flask, DB, upload & SMTP env variables
7. **PH-07** — [deployment/setup_instructions.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/deployment/setup_instructions.md) — Local DB, Flask & static HTML/CSS runbook
8. **PH-08** — [src/requirements.txt](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/requirements.txt) — Python backend package dependencies
9. **PH-09** — [src/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/__init__.py) — Backend source package marker
10. **PH-10** — [src/config.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/config.py) — Flask config & security constants
11. **PH-11** — [src/db.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/db.py) — SQLite connection & `BEGIN IMMEDIATE` transaction helper
12. **PH-12** — [src/app.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/app.py) — Flask app, static views serving, blueprints & error handlers

### Models & Services (Identity, Profile, Dashboard — Track A)
13. **PH-13** — [src/models/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/__init__.py) — Phase 4 Model package exports
14. **PH-14** — [src/models/user.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/user.py) — User creation, domain check & Argon2id hashing
15. **PH-15** — [src/models/user.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/user.py) — Password verification & 15-min lockout logic
16. **PH-16** — [src/models/password_reset_token.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/password_reset_token.py) — Single-use 1-hour reset token lifecycle
17. **PH-17** — [src/models/audit_log.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/audit_log.py) — Immutable AuditLog record writer
18. **PH-18** — [src/models/student.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/student.py) — Student profile CRUD & avatar validation
19. **PH-19** — [src/models/student.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/student.py) — Student dashboard data aggregation query
20. **PH-20** — [src/services/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/services/__init__.py) — Services package marker
21. **PH-21** — [src/services/email_service.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/services/email_service.py) — SMTP STARTTLS email dispatcher

### Controllers (Identity & Student — Track A)
22. **PH-22** — [src/controllers/__init__.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/__init__.py) — Phase 4 Blueprint registry
23. **PH-23** — [src/controllers/auth_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/auth_controller.py) — Student registration endpoint (FR-01)
24. **PH-24** — [src/controllers/auth_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/auth_controller.py) — Login, lockout & logout endpoints (FR-02)
25. **PH-25** — [src/controllers/auth_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/auth_controller.py) — Password reset endpoints & RBAC decorators (FR-02)
26. **PH-26** — [src/controllers/student_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/student_controller.py) — Profile & avatar upload endpoints (FR-03)
27. **PH-27** — [src/controllers/student_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/student_controller.py) — Dashboard & badge-clear endpoints (FR-04)

### HTML/CSS Views Shell & Auth/Profile/Dashboard UI (Track A)
28. **PH-28** — [src/views/css/styles.css](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/css/styles.css) — Demo design tokens, base CSS & 360px rules
29. **PH-29** — [src/views/assets/images/README.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/assets/images/README.md) — Brand logo & dynamic `/uploads/` image convention
30. **PH-30** — [src/views/js/api-client.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/api-client.js) — Fetch wrapper, header hydration, dropdowns & toast
31. **PH-31** — [src/views/login.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/login.html) / [index.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/index.html) — Dynamic left showcase pulse cards slot
32. **PH-32** — [src/views/login.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/login.html) — Sign-in form, lockout banner & reset flow (FR-02)
33. **PH-33** — [src/views/login.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/login.html) — Student registration tab/form slots (FR-01)
34. **PH-34** — [src/views/js/auth.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/auth.js) — Auth, registration & lockout JS wiring
35. **PH-35** — [src/views/profile.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/profile.html) — Profile card, avatar upload & bio form slots (FR-03)
36. **PH-36** — [src/views/js/profile.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/profile.js) — Profile & `< 2MB` avatar upload JS wiring
37. **PH-37** — [src/views/dashboard.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/dashboard.html) — Dashboard KPIs, timeline, clubs & Fast Pass slots (FR-04)
38. **PH-38** — [src/views/js/dashboard.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/dashboard.js) — Dashboard feed, badges & Fast Pass JS wiring

### Tests (Shared + Track A)
39. **PH-39** — [tests/conftest.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/conftest.py) — Pytest temp SQLite DB & Flask test client
40. **PH-40** — [tests/test_auth.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_auth.py) — Registration, lockout & reset tests (FR-01, FR-02)
41. **PH-41** — [tests/test_student_profile_dashboard.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_student_profile_dashboard.py) — Profile, avatar & dashboard tests (FR-03, FR-04)

### Events, Capacity, Tickets, Attendance & Reminders (Track B)
42. **PH-42** — [src/models/venue.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/venue.py) — Venue lookup & capacity invariant check
43. **PH-43** — [src/models/event.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event.py) — Event filtering & detail queries (FR-05, FR-06)
44. **PH-44** — [src/models/event.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event.py) — Derived capacity & 24h reminder query (FR-06, FR-08)
45. **PH-45** — [src/models/event_registration.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event_registration.py) — Atomic seat booking, ticket code & withdrawal (FR-07)
46. **PH-46** — [src/models/event_registration.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/event_registration.py) — Roster fetch & attendance check-in (FR-07)
47. **PH-47** — [src/models/bookmark.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/bookmark.py) — Bookmark toggle & reminder sent flag (FR-08)
48. **PH-48** — [src/services/scheduler.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/services/scheduler.py) — Background 24h reminder & cleanup scheduler (FR-08)
49. **PH-49** — [src/controllers/event_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/event_controller.py) — Event list & detail endpoints (FR-05, FR-06)
50. **PH-50** — [src/controllers/event_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/event_controller.py) — Event register & withdraw endpoints (FR-07)
51. **PH-51** — [src/controllers/event_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/event_controller.py) — Officer roster & check-in endpoints (FR-07)
52. **PH-52** — [src/controllers/event_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/event_controller.py) — Bookmark endpoint & `sendDueReminders()` (FR-08)
53. **PH-53** — [src/views/events.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/events.html) — Events filter bar, cards feed & calendar slots (FR-05)
54. **PH-54** — [src/views/event-details.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/event-details.html) — Event hero, capacity bar, Fast Pass & roster slots (FR-06..08)
55. **PH-55** — [src/views/js/events.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/events.js) — Events board, booking, bookmark & roster JS wiring
56. **PH-56** — [tests/test_events_and_tickets.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_events_and_tickets.py) — Events, concurrency, tickets & reminder tests (FR-05..08)

### Clubs, Membership Applications, Review Queue, Offboarding & Report (Track C)
57. **PH-57** — [src/models/club.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/club.py) — Club directory & showcase queries (FR-09)
58. **PH-58** — [src/models/club.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/club.py) — Recruitment check & active/officer rosters (FR-09..12)
59. **PH-59** — [src/models/membership.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/membership.py) — Membership application & duplicate guard (FR-10)
60. **PH-60** — [src/models/membership.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/membership.py) — Officer review queue & atomic decision lock (FR-11)
61. **PH-61** — [src/models/membership.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/models/membership.py) — Member exit, offboarding & leadership handover (FR-12)
62. **PH-62** — [src/controllers/club_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/club_controller.py) — Club directory & showcase endpoints (FR-09)
63. **PH-63** — [src/controllers/membership_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/membership_controller.py) — Club join application endpoint (FR-10)
64. **PH-64** — [src/controllers/membership_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/membership_controller.py) — Review queue & decision endpoints (FR-11)
65. **PH-65** — [src/controllers/membership_controller.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/controllers/membership_controller.py) — Leave, offboard & handover endpoints (FR-12)
66. **PH-66** — [src/views/clubs.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/clubs.html) — Club directory metrics, filters & cards slot (FR-09)
67. **PH-67** — [src/views/club-showcase.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/club-showcase.html) — Club showcase & Join Drawer slots (FR-09, FR-10)
68. **PH-68** — [src/views/club-portal.html](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/club-portal.html) — Officer queue, roster, leave & handover modals (FR-11, FR-12)
69. **PH-69** — [src/views/js/clubs.js](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/src/views/js/clubs.js) — Directory, apply, review & handover JS wiring
70. **PH-70** — [tests/test_clubs_and_memberships.py](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/tests/test_clubs_and_memberships.py) — Directory, apply, review & handover tests (FR-09..12)
71. **PH-71** — [docs/Phase4_Traceability_Report_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Phase4_Traceability_Report_Template.md) — Phase 4 traceability & branch audit report

---

## Part 2: Workload Division Among 3 Working People (Vertical Slices)

Per CSAI 203 Course Project rules, workload is distributed **equitably (4 FRs each)** and **vertically** (each member works across Database/Schema, Model, Controller, HTML/CSS/JS View, and Pytest Tests on their own dedicated branch, merged via Pull Request into `main`/`master` without deleting any branches).

### 1. Omar Ashraf (`202400725`) — Track A: Identity, Security, Profile, Dashboard & App Shell
- **Functional Requirements Owned:** **FR-01, FR-02, FR-03, FR-04** (4 FRs)
- **GitHub Branch:** `feature/auth-profile-dashboard` (do not delete after PR merge)
- **What Omar Builds:**
  - **Shared App, DB & Frontend Shell:** Config, `sqlite3` connection/transaction manager, Flask app serving static views, shared `css/styles.css`, `js/api-client.js` (header/dropdown/toast hydration), logo asset setup, and pytest `conftest.py`.
  - **Database & Seed:** User, Student, WebsiteAdmin, PasswordResetToken, AuditLog schema + seed users/officers.
  - **Models & Services:** `User`, `PasswordResetToken`, `AuditLog`, `Student`, `EmailService` (SMTP STARTTLS).
  - **Controllers:** `AuthController` (`/api/auth/*` + RBAC decorators) and `StudentController` (`/api/students/me*`).
  - **Views (HTML/CSS/JS):** `login.html` / `index.html`, `profile.html`, `dashboard.html` + `js/auth.js`, `js/profile.js`, `js/dashboard.js`.
  - **Tests:** `test_auth.py`, `test_student_profile_dashboard.py`.
- **Assigned Placeholders (37):**
  - Core & Shared Shell: **PH-01✅, PH-04✅, PH-06✅, PH-08, PH-09✅, PH-10✅, PH-11✅, PH-12✅, PH-28✅, PH-29✅, PH-30✅, PH-39✅**
  - Feature Vertical (FR-01..04): **PH-13✅, PH-14✅, PH-15✅, PH-16✅, PH-17✅, PH-18✅, PH-19✅, PH-20✅, PH-21✅, PH-22✅, PH-23✅, PH-24✅, PH-25✅, PH-26✅, PH-27✅, PH-31, PH-32, PH-33, PH-34, PH-35, PH-36, PH-37, PH-38, PH-40, PH-41**

### 2. Abdelrahman Rabee (`202400911`) — Track B: Event Discovery, Capacity, Tickets, Attendance & Reminders
- **Functional Requirements Owned:** **FR-05, FR-06, FR-07, FR-08** (4 FRs)
- **GitHub Branch:** `feature/events-tickets-reminders` (do not delete after PR merge)
- **What Abdelrahman Builds:**
  - **Database & Seed:** Venue, Event, EventRegistration, Bookmark tables + performance indexes + seed venues/events/registrations/bookmarks + Phase 4 setup runbook.
  - **Models & Services:** `Venue`, `Event`, `EventRegistration`, `Bookmark`, and background `scheduler.py`.
  - **Controller:** `EventController` (multi-tag filtering, derived capacity, atomic seat booking + ticket generation, withdrawal, officer attendance check-in, bookmark toggle, `sendDueReminders()`).
  - **Views (HTML/CSS/JS):** `events.html` (calendar + list toggle + multi-tag filters) and `event-details.html` (capacity bar, Digital Fast Pass, bookmark toggle, officer check-in roster) + `js/events.js`.
  - **Tests:** `test_events_and_tickets.py` (including concurrent last-seat booking verification).
- **Assigned Placeholders (18):**
  - Schema, Seed & Docs: **PH-03, PH-05, PH-07**
  - Feature Vertical (FR-05..08): **PH-42, PH-43, PH-44, PH-45, PH-46, PH-47, PH-48, PH-49, PH-50, PH-51, PH-52, PH-53, PH-54, PH-55, PH-56**

### 3. Ahmad Magdy (`202400517`) — Track C: Club Directory, Membership Queue, Offboarding & Phase 4 Report
- **Functional Requirements Owned:** **FR-09, FR-10, FR-11, FR-12** (4 FRs)
- **GitHub Branch:** `feature/clubs-memberships-handover` (do not delete after PR merge)
- **What Ahmad Builds:**
  - **Database & Docs:** Club, Membership (partial unique pending index) & community tables in `schema.sql`, plus the Phase 4 Traceability & GitHub Audit Report (`docs/`).
  - **Models:** `Club` and `Membership` (open auto-admit vs pending, atomic `BEGIN IMMEDIATE` review locking, sole-officer leave invariant, offboarding & leadership handover + `AuditLog`).
  - **Controllers:** `ClubController` (`/api/clubs*`) and `MembershipController` (`/api/clubs/*/apply`, `/applications`, `/decision`, `/leave`, `/offboard`, `/handover`).
  - **Views (HTML/CSS/JS):** `clubs.html`, `club-showcase.html`, `club-portal.html` (officer review queue, leave & leadership handover modals) + `js/clubs.js`.
  - **Tests:** `test_clubs_and_memberships.py` (including concurrent officer review conflict & sole-officer invariant tests).
- **Assigned Placeholders (16):**
  - Schema & Report: **PH-02, PH-71**
  - Feature Vertical (FR-09..12): **PH-57, PH-58, PH-59, PH-60, PH-61, PH-62, PH-63, PH-64, PH-65, PH-66, PH-67, PH-68, PH-69, PH-70**

---

## Part 3: Recommended Execution Order (To Avoid Merge Conflicts)
1. **Step 1 (Day 1 — Shared Foundation on `main`):** Omar merges `PH-01`..`PH-12` and `PH-28`–`PH-30` (DB schema/seed, Flask shell, shared `css/styles.css` & `js/api-client.js`) alongside Ahmad's `PH-03`, `PH-05` and Abdelrahman's `PH-02` so all 3 branches share the same foundation.
2. **Step 2 (Parallel Vertical Development on 3 Separate Branches):**
   - Omar implements **Track A** (`PH-13`..`PH-27`, `PH-31`..`PH-41`) on `feature/auth-profile-dashboard`.
   - Ahmad implements **Track B** (`PH-42`..`PH-56`, `PH-07`) on `feature/events-tickets-reminders`.
   - Abdelrahman implements **Track C** (`PH-57`..`PH-70`) on `feature/clubs-memberships-handover`.
3. **Step 3 (Integration, PR Merges & Traceability Report):**
   - Each member opens a descriptive Pull Request into `main` and merges cleanly (**keeping all 3 branches intact** per the Branch Retention Policy).
   - Abdelrahman finalizes **PH-71** ([docs/Phase4_Traceability_Report_Template.md](file:///D:/Astronial/College/GitHub%20Projects/Campus-Event-Student-Club-Hub/docs/Phase4_Traceability_Report_Template.md) -> exported PDF `CSAI203_Phase4_Team17_202400725.pdf`), and all 3 verify the runnable prototype and `pytest` suite together.
