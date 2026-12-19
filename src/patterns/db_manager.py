"""
=========================================================================
[B1D-01] BONUS 1D (+0.5 Grade — Pattern 1 of 3): Singleton DatabaseManager
Owner: Omar Ashraf (202400725) | Dedicated Branch: bonus/design-patterns
=========================================================================
IMPORTANT: Develop and commit this ONLY on dedicated branch `bonus/design-patterns`!
(Course requires >= 2 patterns from {Singleton, Adapter, Strategy}; we prepare all 3!)

What needs to be built here (Singleton Design Pattern):
- Class `DatabaseManager`:
  - Thread-safe Singleton (`__new__` guarded by `threading.Lock`) ensuring a single coordinated
    database connection/configuration manager instance across the application lifecycle.
  - Exposes:
    - `get_instance()` classmethod & `reset_instance()` (for isolated pytest cleanup).
    - `configure(db_path, timeout=10.0)`
    - `get_connection(db_path=None) -> sqlite3.Connection` (sets Row factory + PRAGMA foreign_keys=ON)
    - `write_transaction(db_path=None)` context manager (`BEGIN IMMEDIATE`, commit/rollback/close).
- Architectural Justification & Trade-Offs (for Bonus Report & Oral Defense):
  - Benefit: Centralizes SQLite pragma enforcement, connection timeouts, and transaction policy.
  - Trade-off: Global instance can complicate parallel test isolation unless `reset_instance()`
    and per-app `DATABASE_PATH` resolution are explicitly supported.
=========================================================================
"""
