# Zewail Pulse — Campus Event & Student Club Hub

**Course:** CSAI 203 – Introduction to Software Engineering (Fall 2026)  
**Team:** Team 17  
**Institution:** Zewail City of Science, Technology and Innovation  

---

## 👥 Team Members

| Name | Student ID | Email | Role |
| :--- | :--- | :--- | :--- |
| Omar Ashraf | 202400725 | omar.ashraf.hamed2017@gmail.com | Team Representative — Admin Governance & DevOps/CI |
| Ahmad Magdy | 202400517 | s-ahmad.elmetwally@zewailcity.edu.eg | Club Content, Budget Ledger, Q&A & NFR Security/Reliability |
| Abdelrahman Rabee | 202400911 | s-abdelrahman.rabee@zewailcity.edu.eg | Event Proposals, Venue Conflict Engine, Charters & Load/Concurrency NFRs |

---

## 📌 Project Overview

**Zewail Pulse** is a containerized Flask + SQLite web platform built for Zewail City students, club officers, and university administrators using MVC architecture. Key capabilities include:
- **Institutional Identity & RBAC:** `@zewailcity.edu.eg` registration, Argon2id password hashing, 5-attempt lockout, single-use password reset tokens, and role guards (`STUDENT`, club officers/treasurers, `ADMIN`).
- **Campus Event Board & Digital Ticketing:** Event discovery with multi-tag search, seat-capacity enforcement, atomic registration, QR/ticket check-in, bookmarking, and automated 24-hour reminders.
- **Student Club Ecosystem:** Club directory, recruitment workflows (`OPEN`, `BY_APPLICATION`, `CLOSED`), leadership handover, pinned announcements, itemized Treasurer budget ledgers, public Q&A forums, and club branding.
- **Proposals, Charters & Admin Governance Console:** Real-time venue scheduling & conflict detection, club charter applications with atomic Club + President provisioning, official campus-wide events, Q&A moderation, Minimum-1 Admin protection, and immutable `AuditLog` tracking.

---

## 📂 Repository Structure

```text
Campus-Event-Student-Club-Hub/
├── .github/workflows/
│   └── ci.yml                 # Automated pytest + Docker build & /api/health CI
├── deployment/
│   ├── schema.sql             # 16-table SQLite relational schema + triggers + indexes
│   ├── seed.sql               # Idempotent development/demo seed dataset
│   ├── .env.example           # Template environment variables
│   └── setup_instructions.md  # Detailed setup & operations runbook
├── docs/                      # SRS, Design Document, Phase 4 & Final Report deliverables
├── src/
│   ├── app.py                 # Flask application factory & /api/health endpoint
│   ├── config.py              # Development / Testing / Production configuration
│   ├── db.py                  # SQLite connections & BEGIN IMMEDIATE ACID transactions
│   ├── requirements.txt       # Python dependencies (Flask, Argon2, Gunicorn, Pytest, Locust)
│   ├── controllers/           # Flask Blueprint REST endpoints (auth, events, clubs, admin, ...)
│   ├── models/                # Domain models & SQLite persistence
│   ├── services/              # Email notifications & background reminder scheduler
│   └── views/                 # Responsive HTML + Tailwind CSS + Vanilla JS views
├── tests/                     # Automated pytest functional & NFR test suites
├── Dockerfile                 # Python 3.11-slim + Gunicorn production image + HEALTHCHECK
├── .dockerignore              # Excludes dev caches, local DBs, secrets & docs from image
├── docker-compose.yml         # Local containerized runner with persistent volumes
└── README.md                  # Repository overview, setup & deliverables
```

---

## 🚀 Setup & Running Instructions

### Prerequisites
- **Option A (Local):** Python `3.11+`, `pip`, Git
- **Option B (Containerized):** Docker Engine / Docker Desktop & Docker Compose

### Option A — Run Locally (Python Virtual Environment)

```bash
# 1. Clone the repository
git clone https://github.com/Omar-astro/Campus-Event-Student-Club-Hub.git
cd Campus-Event-Student-Club-Hub

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
pip install -r src/requirements.txt

# 4. (Optional) Copy environment template
# copy deployment\.env.example deployment\.env

# 5. Start the application (auto-initializes SQLite schema & seed data on first run)
python -m src.app
```

Open `http://127.0.0.1:5000` in your browser (health endpoint: `GET /api/health`).

### Option B — Run with Docker / Docker Compose

```bash
# Build and start using Docker Compose (persists DB and uploads in named volumes)
docker compose up --build

# Or build and run directly with Docker
docker build -t zewail-pulse .
docker run -d --name zewail-pulse -p 5000:5000 zewail-pulse
```

Verify the running container:
```bash
curl http://127.0.0.1:5000/api/health
# Expected: {"database":"connected","status":"ok"}
```

### Running Automated Tests

```bash
# Run the full test suite with Bonus 3 >= 80% coverage gate
python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing --cov-fail-under=80

# Run Admin Governance suite specifically
python -m pytest tests/test_admin_governance.py -v
```

---

## 📄 Relevant Documents & Deliverables

- [Software Requirements Specification (SRS v1.0)](./docs/CSAI203_SRS_Team17_202400725.pdf)
- [Software Design Document (SDD v1.0)](./docs/CSAI203_Design_Document_Team17.pdf)
- [Phase 4 Progress Report](./docs/CSAI203_Phase4_202400725.pdf)
- [Phase 5 Final Project Report](./docs/CSAI203_FinalReport_Team17_202400725.pdf)
- [Bonus Report (Bonus 1A–1D, 2 & 3)](./docs/CSAI203_BonusReport_Team17_202400725.pdf)
- [SRS v2.0 Supplement (FR-21..FR-25)](./docs/CSAI203_SRS_v2_Team17_202400725.pdf)
- [Design Document v2.0 Supplement](./docs/CSAI203_Design_v2_Team17_202400725.pdf)
- [Detailed Deployment & Setup Runbook](./deployment/setup_instructions.md)
