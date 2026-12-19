"""
[P5-42a] NFR-4 Reliability & Fault-Recovery Verification
Owner: Ahmad Magdy (202400517)
Simple pytest checks for SRS NFR-4 (No stack traces exposed + < 5s DB recovery).
"""

import time
import src.app as app_module
from src.db import DatabaseError


def test_nfr4_no_raw_stack_traces_on_error(client, monkeypatch):
    def broken_conn(*args, **kwargs):
        raise DatabaseError("simulated sqlite3 operational failure")

    monkeypatch.setattr(app_module, "get_db_connection", broken_conn)

    res = client.get("/api/health")
    assert res.status_code == 503
    body = res.get_data(as_text=True)
    assert "Traceback" not in body
    assert ".py" not in body
    assert "sqlite3" not in body.lower()


def test_nfr4_rapid_health_recovery_under_5_seconds(client, monkeypatch):
    real_get_conn = app_module.get_db_connection

    def fail_conn(*args, **kwargs):
        raise DatabaseError("temporary DB outage")

    # Simulate DB outage -> /api/health returns 503 cleanly
    monkeypatch.setattr(app_module, "get_db_connection", fail_conn)
    assert client.get("/api/health").status_code == 503

    # Restore DB connection and measure recovery time
    monkeypatch.setattr(app_module, "get_db_connection", real_get_conn)
    start = time.perf_counter()
    res = client.get("/api/health")
    elapsed = time.perf_counter() - start

    assert res.status_code == 200
    assert res.get_json().get("status") == "ok"
    assert elapsed < 5.0


# =========================================================================
# NOTE FOR TEAMMATES (Omar - [P5-36] Dockerfile / [P5-37] docker-compose.yml):
# Docker Chaos Restart Check cannot be automated until Dockerfile is built.
# Once Dockerfile is ready, run:
#   docker restart <container_name>
# and poll http://127.0.0.1:5000/api/health until 200 OK (< 5.0s) and
# paste the command output into FinalReport.pdf.
# =========================================================================
