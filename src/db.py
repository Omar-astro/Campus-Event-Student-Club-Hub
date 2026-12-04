# ============================================================================
# Zewail Pulse — SQLite Database Connection & Transaction Manager Template
# Reference: SDD Section 2.2, 4.1.3, 4.4.1 & SRS NFR-4 / NFR-5
# Note: Code removed — replace placeholder comment with sqlite3 helpers.
# ============================================================================

# [PH-11] SQLite Connection Factory, Foreign Keys & ACID Transaction Helper
# What needs to be built here:
# - get_db_connection(db_path=None): open sqlite3.connect(..., detect_types=...) with timeout=10.0,
#   set row_factory = sqlite3.Row, and execute "PRAGMA foreign_keys = ON;" on every connection.
# - Context manager write_transaction(db_path=None): executes "BEGIN IMMEDIATE;" before yielding connection,
#   commits on clean exit, rolls back on any exception, and closes safely (prevents race conditions in FR-07, FR-11).
# - init_db(db_path, schema_path, seed_path=None): executes deployment/schema.sql (and optional seed.sql)
#   idempotently when initializing a fresh database.
# - Transient DB connection recovery/error wrapping (NFR-4: no raw stack traces leaked to callers).
