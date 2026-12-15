<!-- =========================================================================
[P5-43] Phase 5 Complete Local, Docker & Testing Setup Runbook (Template)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be written here (replaces Phase 4 [PH-07] placeholder):
1. Prerequisites:
   - Python 3.10+, Git, SQLite3 (optional CLI), Docker Desktop (for containerized execution),
     modern web browser (Chrome/Firefox/Edge/Safari).
2. Local Setup & Environment Configuration:
   - Create virtual environment (`python -m venv .venv`), activate it.
   - Install dependencies: `pip install -r src/requirements.txt`.
   - Copy `deployment/.env.example` to `deployment/.env` and explain non-sensitive defaults.
3. Database Initialization & Seeding:
   - Automatic first-run initialization via `src/app.py` OR manual reset command using
     `deployment/schema.sql` and `deployment/seed.sql` (including seeded demo credentials table:
     Admin, Student, Club President, Club Treasurer, Event Head).
4. Running Locally:
   - `python -m src.app` -> verify `http://127.0.0.1:5000/api/health` returns `{"status": "ok"}`.
5. Running with Docker (Phase 5 Requirement):
   - `docker build -t zewail-pulse .`
   - `docker run -p 5000:5000 zewail-pulse`
   - Or `docker compose up --build`
6. Running Automated Tests & NFR Verification:
   - Full suite: `python -m pytest -v`
   - Coverage (Bonus 3): `python -m pytest -v --cov=src/controllers --cov=src/repositories --cov-fail-under=80`
   - NFR-1 Load Test: `locust -f tests/nfr/locustfile.py --headless -u 200 -r 20 -t 60s --host http://127.0.0.1:5000`
========================================================================= -->
