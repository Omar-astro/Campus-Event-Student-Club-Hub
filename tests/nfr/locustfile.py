"""
=========================================================================
[P5-39] NFR-1 Performance Verification: Locust Load Test (200 Concurrent Users)
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS Section 3.4 — NFR-1 Performance):
- Tool: Locust (`locust -f tests/nfr/locustfile.py --headless -u 200 -r 20 -t 60s --host http://127.0.0.1:5000`)
- Pass Criteria to prove & capture for FinalReport.pdf:
  - 200 concurrent virtual users.
  - 95th percentile response time < 2.0s.
  - 99th percentile response time < 3.0s.
  - 0% dropped connections / HTTP 5xx errors.
- User Tasks to simulate (tracing to FR-04, FR-05, FR-06, FR-07, FR-09):
  1. GET /api/events (filtered & unfiltered discovery board).
  2. GET /api/events/<id> (event detail with derived capacity).
  3. GET /api/clubs & GET /api/clubs/<id> (club directory & showcase).
  4. Authenticated Student: login once in on_start(), then query GET /api/students/me/dashboard.
  5. GET /api/health (liveness probe).
=========================================================================
"""
