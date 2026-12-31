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


def initialize_database(database_path: str | Path) -> None:
    """Apply every numbered SQL migration in order, once per database."""
    connection = open_database(database_path)
    try:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )"""
        )
        applied = {
            row["version"]
            for row in connection.execute("SELECT version FROM schema_migrations")
        }
        migrations = sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9][0-9]_*.sql"))
        for migration in migrations:
            try:
                version = int(migration.name.split("_", 1)[0])
            except (ValueError, IndexError):
                continue
            if version in applied:
                continue
            connection.executescript(migration.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                (version, datetime.now(timezone.utc).isoformat()),
            )
            applied.add(version)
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
