"""Bonus 1D (B1D-01): Thread-safe Singleton DatabaseManager."""

from contextlib import contextmanager
import os
import sqlite3
import threading
from typing import Iterator, Optional

from flask import current_app, has_app_context

from src.config import BaseConfig
from src.db import DatabaseError


class DatabaseManager:
    """Thread-safe Singleton managing SQLite connections, PRAGMA policy, and transactions."""

    _instance: Optional["DatabaseManager"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "DatabaseManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instance = instance
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._db_path: str | None = None
        self._timeout: float = 10.0
        self._initialized = True

    @classmethod
    def get_instance(cls) -> "DatabaseManager":
        """Return the singleton DatabaseManager instance."""
        return cls()

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (intended for isolated unit test cleanup)."""
        with cls._lock:
            cls._instance = None

    def configure(self, db_path: str | None, timeout: float = 10.0) -> "DatabaseManager":
        """Update default database path and lock-wait timeout policy."""
        if timeout <= 0:
            raise ValueError("Database timeout must be greater than zero.")
        self._db_path = db_path
        self._timeout = float(timeout)
        return self

    def resolve_db_path(self, db_path: str | None = None) -> str:
        """Resolve SQLite file path from explicit arg, Flask app config, singleton config, or default."""
        if db_path:
            return db_path
        if has_app_context():
            return current_app.config.get("DATABASE_PATH", BaseConfig.DATABASE_PATH)
        if self._db_path:
            return self._db_path
        return BaseConfig.DATABASE_PATH

    def get_connection(self, db_path: str | None = None) -> sqlite3.Connection:
        """Open a SQLite connection enforcing Row factory and PRAGMA foreign_keys=ON."""
        resolved_path = self.resolve_db_path(db_path)
        if resolved_path != ":memory:":
            parent_dir = os.path.dirname(os.path.abspath(resolved_path))
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

        try:
            conn = sqlite3.connect(
                resolved_path,
                timeout=self._timeout,
                detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
        except sqlite3.Error as exc:
            raise DatabaseError("Unable to connect to the database.") from exc

    @contextmanager
    def write_transaction(self, db_path: str | None = None) -> Iterator[sqlite3.Connection]:
        """Context manager wrapping atomic BEGIN IMMEDIATE SQLite write transactions."""
        conn = self.get_connection(db_path)
        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError("Database write transaction failed.") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


__all__ = ["DatabaseManager"]
