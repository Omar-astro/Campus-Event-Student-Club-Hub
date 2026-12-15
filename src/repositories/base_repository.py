"""
=========================================================================
[B1C-01b] BONUS 1C (+1.0 Grade): Abstract BaseRepository
Owner: Omar Ashraf (202400725) | Dedicated Branch: bonus/repository-pattern
=========================================================================
What needs to be built here:
- Class `BaseRepository(ABC)`:
  - Accepts optional `db_manager` (dependency injection -> works seamlessly with Bonus 1D
    DatabaseManager Singleton or an in-memory/mock DB in unit tests!).
  - Provides helper methods:
    - `fetch_one(sql, params=(), conn=None) -> dict | None`
    - `fetch_all(sql, params=(), conn=None) -> list[dict]`
    - `execute(sql, params=(), conn=None) -> int` (lastrowid / rowcount)
    - `transaction()` -> context manager delegating to `BEGIN IMMEDIATE` write_transaction().
- Zero business-logic HTTP status codes inside repositories; raise domain exceptions
  (`NotFoundError`, `ConflictError`, `InvariantViolationError`, `DatabaseError`).
=========================================================================
"""
