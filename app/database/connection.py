from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def open_database(database_path: str | Path) -> sqlite3.Connection:
    """Open a local database with foreign-key enforcement enabled."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    if str(path) != ":memory:":
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
    return connection


def _execute_migration_script(connection: sqlite3.Connection, script: str) -> None:
    """Execute a SQL migration statement-by-statement inside the caller's transaction.

    sqlite3.Connection.executescript() implicitly commits a pending transaction.
    That behavior could leave a partially applied migration when a later statement
    fails. complete_statement() also keeps multi-line statements and trigger bodies
    together while preserving the surrounding transaction.
    """
    pending: list[str] = []
    for line in script.splitlines():
        pending.append(line)
        candidate = "\n".join(pending)
        if sqlite3.complete_statement(candidate):
            statement = candidate.strip()
            if statement:
                connection.execute(statement)
            pending.clear()

    remainder = "\n".join(pending).strip()
    if remainder:
        raise sqlite3.OperationalError("Incomplete SQL statement at end of migration")


def initialize_database(database_path: str | Path) -> None:
    """Apply numbered SQL migrations atomically and safely under concurrent startup."""
    connection = open_database(database_path)
    try:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )"""
        )
        migrations = sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9][0-9]_*.sql"))
        for migration in migrations:
            try:
                version = int(migration.name.split("_", 1)[0])
            except (ValueError, IndexError):
                continue

            # Acquire the write lock before checking the migration version. A second
            # application instance will re-check after the first one commits.
            connection.execute("BEGIN IMMEDIATE")
            try:
                applied = connection.execute(
                    "SELECT 1 FROM schema_migrations WHERE version = ?",
                    (version,),
                ).fetchone()
                if applied is None:
                    _execute_migration_script(
                        connection, migration.read_text(encoding="utf-8")
                    )
                    connection.execute(
                        "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                        (version, datetime.now(timezone.utc).isoformat()),
                    )
                connection.commit()
            except Exception:
                connection.rollback()
                raise
    finally:
        connection.close()


def allocate_register_number(
    connection: sqlite3.Connection, facility_id: str, now: str | None = None
) -> int:
    """Reserve the next non-reusable register number inside an immediate transaction."""
    timestamp = now or datetime.now(timezone.utc).isoformat()
    connection.execute("BEGIN IMMEDIATE")
    try:
        row = connection.execute(
            """SELECT next_value FROM number_sequences
               WHERE facility_id = ? AND sequence_name = 'committal'""",
            (facility_id,),
        ).fetchone()
        if row is None:
            number = 1
            connection.execute(
                """INSERT INTO number_sequences
                   (facility_id, sequence_name, next_value, updated_at)
                   VALUES (?, 'committal', 2, ?)""",
                (facility_id, timestamp),
            )
        else:
            number = int(row["next_value"])
            connection.execute(
                """UPDATE number_sequences SET next_value = ?, updated_at = ?
                   WHERE facility_id = ? AND sequence_name = 'committal'""",
                (number + 1, timestamp, facility_id),
            )
        connection.commit()
        return number
    except Exception:
        connection.rollback()
        raise


def new_id() -> str:
    return str(uuid4())
