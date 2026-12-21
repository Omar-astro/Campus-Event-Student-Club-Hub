from contextlib import contextmanager
import os
import sqlite3
from typing import Iterator

from flask import current_app, has_app_context

from src.config import BaseConfig


class DatabaseError(Exception):
    """Sanitized database exception that hides raw SQLite internals."""


def _resolve_db_path(db_path: str | None = None) -> str:
    """Resolve database path from argument, active Flask config, or BaseConfig."""
    if db_path:
        return db_path
    if has_app_context():
        return current_app.config.get("DATABASE_PATH", BaseConfig.DATABASE_PATH)
    return BaseConfig.DATABASE_PATH


def get_db_connection(db_path: str | None = None) -> sqlite3.Connection:
    """
    Open a SQLite connection with foreign keys enabled and dict-like Row access.

    Sets timeout=10.0, PARSE_DECLTYPES, row_factory=sqlite3.Row, and PRAGMA foreign_keys=ON.
    """
    resolved_path = _resolve_db_path(db_path)
    if resolved_path != ":memory:":
        parent_dir = os.path.dirname(os.path.abspath(resolved_path))
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

    try:
        conn = sqlite3.connect(
            resolved_path,
            timeout=10.0,
            detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as exc:
        raise DatabaseError("Unable to connect to the database.") from exc


@contextmanager
def write_transaction(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    """
    Context manager for ACID write transactions using BEGIN IMMEDIATE.

    Prevents concurrent write races, commits on clean exit, rolls back on any exception, and closes safely.
    """
    conn = get_db_connection(db_path)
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


def init_db(
    db_path: str | None = None,
    schema_path: str | None = None,
    seed_path: str | None = None,
) -> None:
    """
    Initialize a SQLite database idempotently from schema.sql and optional seed.sql.
    """
    if schema_path is None:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        schema_path = os.path.join(project_root, "deployment", "schema.sql")

    conn = get_db_connection(db_path)
    try:
        with open(schema_path, "r", encoding="utf-8") as schema_file:
            conn.executescript(schema_file.read())

        evolution_path = os.path.join(os.path.dirname(schema_path), "schema_v2_evolution.sql")
        if os.path.exists(evolution_path) and os.path.abspath(evolution_path) != os.path.abspath(schema_path):
            with open(evolution_path, "r", encoding="utf-8") as evolution_file:
                conn.executescript(evolution_file.read())

        if seed_path and os.path.exists(seed_path):
            with open(seed_path, "r", encoding="utf-8") as seed_file:
                conn.executescript(seed_file.read())

        conn.commit()
    except sqlite3.Error as exc:
        conn.rollback()
        raise DatabaseError("Database initialization failed.") from exc
    finally:
        conn.close()

