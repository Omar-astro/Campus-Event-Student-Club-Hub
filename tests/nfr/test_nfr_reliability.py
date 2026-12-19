"""
=========================================================================
[P5-42a] NFR-4 Reliability & Fault-Recovery Verification
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS Section 3.4 — NFR-4 Reliability & Recovery):
- Traces to: All FRs (FR-01 to FR-20)
- Pass Criteria to prove & document in FinalReport.pdf:
  1. Zero Raw Stack Traces Exposed:
     - Inject a simulated DatabaseError / SQLite operational failure and an unexpected Exception.
     - Assert HTTP 500/503 returns clean JSON or styled HTML error notice containing NO 'Traceback',
       NO '.py' line references, and NO raw sqlite3 error strings.
  2. Rapid Recovery (< 5.0s):
     - Point DATABASE_PATH temporarily to an unreachable path -> verify /api/health returns 503
       cleanly without crashing the app process.
     - Restore DATABASE_PATH -> measure elapsed time until /api/health returns 200 {"status":"ok"};
       assert recovery_time < 5.0s.
  3. Docker Chaos Restart Check (document command + timing output in FinalReport.pdf):
     - `docker restart <container>` -> poll `/api/health` -> verify < 5.0s recovery.
=========================================================================
"""
