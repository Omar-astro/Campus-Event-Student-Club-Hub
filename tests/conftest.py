# ============================================================================
# Zewail Pulse — Pytest Fixtures Template
# Reference: SDD Section 3.3 & Phase 4 Verification
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-39] Isolated SQLite Test Database, Flask Test Client & Auth Helpers
# What needs to be built here:
# - Fixture temp_db(tmp_path): create fresh SQLite DB initialized with deployment/schema.sql
#   and deployment/seed.sql per test function.
# - Fixture client(temp_db): configure Flask TestingConfig pointing to temp_db and temp UPLOAD_FOLDER,
#   mock EmailService dispatchers to capture sent emails without live SMTP, and yield app.test_client().
# - Helper login_as(client, email, password): convenience helper for authenticated test sessions.
