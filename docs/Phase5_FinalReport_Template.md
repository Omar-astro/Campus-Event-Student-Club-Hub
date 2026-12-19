<!-- =========================================================================
[P5-45] Final Project Report Template (5–8 Pages PDF)
Owner: Ahmad Magdy (202400517) + All Team Contributions
Target Export Filename: CSAI203_FinalReport_Team17_202400725.pdf
IMPORTANT SUBMISSION SEPARATION RULE:
- Do NOT include Bonus reports, SRS v2, Design v2, or bonus-only sections inside
  the Phase 5 Moodle ZIP! Put those exclusively in the separate Bonus ZIP.
========================================================================= -->

# Zewail Pulse — Phase 5 Final Project Report (Template)

> **Official Cover Page Required (Course Project Spec pp. 15–16):**
> - Zewail City of Science, Technology and Innovation / University of Science and Technology / School of Computational Sciences and Artificial Intelligence
> - CSAI 203 - Fall 2026 | Introduction to Software Engineering
> - Project Name: Zewail Pulse (Campus Event & Student Club Hub)
> - Report Title: Phase 5 — Final Project Report
> - Team Number: Team 17 (Omar Ashraf 202400725, Abdelrahman Rabee 202400911, Ahmad Magdy 202400517)
> - Representative Contact: `s-omar.amahmoud@zewailcity.edu.eg` | Date: `<Submission Date>`

---

## 1. Testing & Verification Summary (Target: ~2 pages)
- **1.1 Manual & Automated Testing Process:** Pytest unit/API suite structure, isolated temporary SQLite DB fixture (`conftest.py`), GitHub Actions CI/CD automated test + Docker build verification.
- **1.2 Complete FR-01 to FR-20 Traceability & Unit Test Coverage Table:** Map all 20 SRS Functional Requirements to test files, pass counts, and owning team member/branch.
- **1.3 Non-Functional Requirements (NFR-1 to NFR-5) Empirical Proof:**
  - NFR-1 Performance (Locust 200 concurrent users: p95, p99, 0% dropped).
  - NFR-2 Security (Argon2id hashes, lockout, RBAC, SQLi, upload validation).
  - NFR-3 Usability & Accessibility (Lighthouse >= 90, 360px viewport, 5-user < 60s task log).
  - NFR-4 Reliability & Recovery (DB drop chaos test, < 5s recovery, 0 stack traces).
  - NFR-5 Concurrency & Data Integrity (50 simultaneous last-seat bookings -> 1 pass / 49 409; venue lock; review lock).

## 2. User Documentation (Target: ~2 pages)
- **2.1 Prerequisites:** Python 3.10+, Git, Docker Desktop (optional for containerized run), modern browser.
- **2.2 Installation & Local Execution Commands:** venv setup, `pip install -r src/requirements.txt`, `.env` configuration, DB init/seed, `python -m src.app`, `python -m pytest -v`.
- **2.3 Docker Execution Commands:** `docker build -t zewail-pulse .`, `docker run -p 5000:5000 zewail-pulse` (or `docker compose up --build`), health check `/api/health`.
- **2.4 End-User Guide by Role:**
  - Seeded Demo Credentials (Admin, Student, Club President, Club Treasurer, Event Head).
  - Visitor & Student workflows (Register, Dashboard, Events/Tickets/Bookmarks, Club Directory/Join, Found a Club Charter).
  - Club Officer & Treasurer workflows (Membership Queue, Attendance Check-In, Announcements, Budget Ledger, Q&A, Branding, Event Proposals).
  - Website Administrator workflows (Proposal Review/Cancellation, Charter Activation, Official Events, Content Moderation, Audit Log).

## 3. Technical Documentation (Target: ~2–3 pages)
- **3.1 High-Level Monolithic MVC Architecture:** Request lifecycle (View -> Controller Blueprint -> Model -> SQLite) + APScheduler background worker + SMTP EmailService.
- **3.2 MVC Codebase Structure:** Directory map covering all 16 Models (`src/models/`), 10 Controllers (`src/controllers/`), Views (`src/views/`), Services (`src/services/`), Tests (`tests/`), Deployment (`deployment/`), CI/CD (`.github/workflows/ci.yml`), and `Dockerfile`.
- **3.3 REST API Endpoints Reference Table:** Method, Path, Auth/Role, FR, and Status Codes for all blueprints.
- **3.4 Database Schema & Core System Invariants:** 16 SQLite tables, triggers (`trg_event_capacity_*`), partial unique indexes, derived fields (`availableSeats`, `budgetBalance`), Minimum 1 Admin guard, Minimum 1 Officer guard.
- **3.5 Key Technical Assumptions & Constraints.**

## 4. Appendix (Excluded from 5–8 Page Limit)
- **A.1** Application Screenshots (Dashboard, Events, Club Portal, Proposals, Charter, Admin Console).
- **A.2** GitHub Actions Green CI/CD Run & Docker Verification Logs.
- **A.3** Locust NFR-1 Charts, Lighthouse NFR-3 Reports, and GitHub Branch/PR Audit Summary.
