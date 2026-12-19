"""Bonus 1C (B1C-01b): Abstract BaseRepository isolating SQLite queries and transactions."""

from abc import ABC, abstractmethod
from contextlib import contextmanager
from typing import Any, Iterator

from src.db import DatabaseError, get_db_connection, write_transaction
from src.patterns.db_manager import DatabaseManager


class RepositoryError(Exception):
    """Base domain exception raised by repositories without HTTP coupling."""


class NotFoundError(RepositoryError):
    """Raised when a requested record does not exist."""


class ConflictError(RepositoryError):
    """Raised on uniqueness or state-transition conflicts."""


class InvariantViolationError(RepositoryError):
    """Raised when a domain invariant (such as Min-1 Active Admin) would be violated."""


class BaseRepository(ABC):
    """Abstract base repository encapsulating SQLite access and BEGIN IMMEDIATE transactions."""

    def __init__(self, db_manager: Any = None) -> None:
        self.db_manager = db_manager or DatabaseManager.get_instance()

    @property
    @abstractmethod
    def table_name(self) -> str:
        """Primary SQLite table managed by this repository."""

    def _open_connection(self):
        if self.db_manager is not None and hasattr(self.db_manager, "get_connection"):
            return self.db_manager.get_connection()
        return get_db_connection()

    @contextmanager
    def transaction(self) -> Iterator[Any]:
        """Provide an atomic BEGIN IMMEDIATE SQLite write transaction."""
        if self.db_manager is not None and hasattr(self.db_manager, "write_transaction"):
            with self.db_manager.write_transaction() as conn:
                yield conn
            return
        with write_transaction() as conn:
            yield conn

    def fetch_one(self, sql: str, params: tuple | list = (), conn: Any = None) -> dict | None:
        """Execute a read query and return a single dict row or None."""
        if conn is not None:
            row = conn.execute(sql, params).fetchone()
            return dict(row) if row is not None else None

        own_conn = self._open_connection()
        try:
            row = own_conn.execute(sql, params).fetchone()
            return dict(row) if row is not None else None
        finally:
            own_conn.close()

    def fetch_all(self, sql: str, params: tuple | list = (), conn: Any = None) -> list[dict]:
        """Execute a read query and return all rows as a list of dicts."""
        if conn is not None:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

        own_conn = self._open_connection()
        try:
            rows = own_conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        finally:
            own_conn.close()

    def execute(self, sql: str, params: tuple | list = (), conn: Any = None) -> int:
        """Execute a write statement, returning lastrowid for INSERTs or rowcount otherwise."""
        if conn is not None:
            cursor = conn.execute(sql, params)
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount

        with self.transaction() as tx_conn:
            cursor = tx_conn.execute(sql, params)
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount


__all__ = [
    "BaseRepository",
    "RepositoryError",
    "NotFoundError",
    "ConflictError",
    "InvariantViolationError",
    "DatabaseError",
]
