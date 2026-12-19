# Zewail Pulse — Local, Docker & Testing Setup Runbook

Complete setup, database initialization, containerized deployment, and automated verification instructions for **Zewail Pulse (Campus Event & Student Club Hub — Team 17, CSAI 203)**.

---

## 1. Prerequisites

- **Python 3.10+** (tested on Python 3.11 and 3.12)
- **Git**
- **Docker Desktop** (for containerized build and `docker compose` execution)
- **SQLite 3 CLI** *(optional — Python's built-in `sqlite3` module handles initialization automatically)*
- **Modern Web Browser** (Chrome, Firefox, Edge, or Safari)

---

## 2. Local Setup & Environment Configuration

1. Clone the repository and enter the project directory:
   ```bash
   git clone https://github.com/Omar-astro/Campus-Event-Student-Club-Hub.git
   cd Campus-Event-Student-Club-Hub
   ```

2. Create and activate a Python virtual environment:
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. Install Python dependencies:
   ```bash
   pip install -r src/requirements.txt
   ```

4. Configure environment variables:
   - Copy `deployment/.env.example` to `deployment/.env`:
     ```bash
     cp deployment/.env.example deployment/.env
     ```
   - Default non-sensitive values work out of the box for local development:
     - `FLASK_ENV=development`
     - `SECRET_KEY` (override with a random string in production)
     - `DATABASE_PATH=deployment/zewail_pulse.db`
     - `UPLOAD_FOLDER=uploads`
     - `SMTP_ENABLED=false` (emails log safely to console unless SMTP credentials are configured)

---

## 3. Database Initialization & Seeding

### Automatic First-Run Initialization
Running `python -m src.app` automatically creates `deployment/zewail_pulse.db` from `deployment/schema.sql` and seeds demo records from `deployment/seed.sql` if the database file does not yet exist.

### Manual Reset & Re-Seed
To wipe and rebuild the local SQLite database from scratch:
```bash
python -c "import os; os.path.exists('deployment/zewail_pulse.db') and os.remove('deployment/zewail_pulse.db'); from src.db import init_db; init_db('deployment/zewail_pulse.db', 'deployment/schema.sql', 'deployment/seed.sql'); print('Database initialized.')"
```

### Seeded Demo Accounts
| Role | Email | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Website Admin (`SUPER_ADMIN`)** | `admin@zewailcity.edu.eg` | `Admin@1234` | Full access to `/admin.html` governance console |
| **Club President (AI Club)** | `ahmed@zewailcity.edu.eg` | `Student@1234` | Officer access to Club Portal & Event Proposals |
| **Club Treasurer (AI Club)** | `s-ahmad.magdy@zewailcity.edu.eg` | `Student@1234` | Manages AI Club itemized budget ledger |
| **Event Head (AI Club)** | `s-abdelrahman.rabee@zewailcity.edu.eg` | `Student@1234` | Officer access for event proposals & check-in |
| **Student** | `s-omar.ashraf@zewailcity.edu.eg` | `Student@1234` | Standard student account (event registration, bookmarks, charters) |

---

## 4. Running Locally

Start the Flask development server from the repository root:
```bash
python -m src.app
```

Verify the server and SQLite connection are healthy:
```bash
curl http://127.0.0.1:5000/api/health
```
Expected HTTP `200` response:
```json
{"status": "ok", "database": "connected"}
```
Open `http://127.0.0.1:5000/` in your browser to access Zewail Pulse.

---

## 5. Running with Docker

### Option A: Docker Build & Run (Production Gunicorn Image)
```bash
docker build -t zewail-pulse .
docker run --rm -p 5000:5000 -e SECRET_KEY=change-me -e FLASK_ENV=development zewail-pulse
```
*(Note: Passing `-e FLASK_ENV=development` disables `SESSION_COOKIE_SECURE` when testing over plain `http://localhost:5000`; omit it behind HTTPS in production.)*

### Option B: Docker Compose (Recommended for Local & NFR-4 Recovery Testing)
```bash
docker compose up --build
```
Docker Compose mounts persistent named volumes (`zewail_db` and `zewail_uploads`), exposes port `5000`, and automatically restarts the container (`restart: unless-stopped`).

Verify container health:
```bash
curl http://127.0.0.1:5000/api/health
```

---

## 6. Running Automated Tests & NFR Verification

### Full Unit, API & Concurrency Test Suite
```bash
python -m pytest -v
```

### NFR-5 Concurrency Stress Suite (50-Thread Last-Seat & Proposal Locks)
```bash
python -m pytest -v tests/nfr/test_nfr_concurrency.py
```

### NFR-1 Load Test (Locust — 200 Concurrent Users)
1. Start the application locally (`python -m src.app`) or via Docker (`docker compose up`).
2. Run the headless 200-user Locust benchmark against `http://127.0.0.1:5000`:
   ```bash
   locust -f tests/nfr/locustfile.py --headless -u 200 -r 20 -t 60s --host http://127.0.0.1:5000
   ```
   The script automatically evaluates NFR-1 pass/fail thresholds (`p95 < 2000ms`, `p99 < 3000ms`, `0% failed requests`).

### Code Coverage Gate (Bonus 3)
```bash
python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-report=term-missing --cov-fail-under=80
```
