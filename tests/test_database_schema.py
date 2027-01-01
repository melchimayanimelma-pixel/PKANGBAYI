import sqlite3

import pytest

from app.database import allocate_register_number, initialize_database, open_database
from app.database.connection import new_id


def test_initial_schema_creates_core_tables(tmp_path):
    database = tmp_path / "pkangb ay i.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    try:
        names = {row["name"] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(documents)")}
        assert "medical_confidential" in columns
        assert {
            "persons", "penal_files", "detention_titles", "committal_records",
            "documents", "audit_events", "legal_alerts", "schema_migrations",
            "import_batches", "import_batch_rows", "greffe_operations",
        }.issubset(names)
        versions = {row["version"] for row in connection.execute("SELECT version FROM schema_migrations")}
        assert versions == {1, 2, 3, 4, 5, 6, 7}
    finally:
        connection.close()


def test_register_number_is_sequential_and_not_reused(tmp_path):
    database = tmp_path / "pkangb ay i.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    try:
        facility_id = new_id()
        connection.execute(
            """INSERT INTO facilities(id, official_name, facility_type, created_at)
               VALUES (?, 'Établissement fictif', 'civil', '2026-12-24T08:00:00Z')""",
            (facility_id,),
        )
        assert allocate_register_number(connection, facility_id) == 1
        assert allocate_register_number(connection, facility_id) == 2
        assert allocate_register_number(connection, facility_id) == 3
    finally:
        connection.close()


def test_foreign_keys_reject_committal_without_person(tmp_path):
    database = tmp_path / "pkangb ay i.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """INSERT INTO committal_records
                   (id, facility_id, person_id, penal_file_id, detention_title_id,
                    register_number, admitted_at, registered_at, register_entry_snapshot,
                    created_at)
                   VALUES ('x', 'missing-facility', 'missing-person', 'missing-file',
                           'missing-title', 1, '2026-12-24', '2026-12-24', '{}', '2026-12-24')"""
            )
    finally:
        connection.close()


def test_initialization_is_idempotent(tmp_path):
    database = tmp_path / "pkangb ay i.sqlite3"
    initialize_database(database)
    initialize_database(database)
    connection = open_database(database)
    try:
        assert {row["version"] for row in connection.execute("SELECT version FROM schema_migrations")} == {1, 2, 3, 4, 5, 6, 7}
    finally:
        connection.close()


def test_audit_events_cannot_be_updated_or_deleted(tmp_path):
    database = tmp_path / "audit.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    try:
        connection.execute(
            """INSERT INTO audit_events
               (id, occurred_at_utc, action, entity_type, event_hash)
               VALUES ('audit-1', '2026-12-24T08:00:00Z', 'CREATE', 'person', 'hash')"""
        )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("UPDATE audit_events SET action = 'ALTER' WHERE id = 'audit-1'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM audit_events WHERE id = 'audit-1'")
    finally:
        connection.close()


def test_failed_migration_is_rolled_back_atomically(tmp_path, monkeypatch):
    from app.database import connection as database_connection

    migrations = tmp_path / "migrations"
    migrations.mkdir()
    (migrations / "0001_broken.sql").write_text(
        "CREATE TABLE should_rollback (id INTEGER PRIMARY KEY);" + chr(10)
        + "INSERT INTO table_that_does_not_exist(id) VALUES (1);",
        encoding="utf-8",
    )
    monkeypatch.setattr(database_connection, "MIGRATIONS_DIR", migrations)
    database = tmp_path / "atomic.sqlite3"

    with pytest.raises(sqlite3.OperationalError, match="no such table"):
        initialize_database(database)

    connection = open_database(database)
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        versions = {
            row["version"]
            for row in connection.execute("SELECT version FROM schema_migrations")
        }
        assert "should_rollback" not in tables
        assert versions == set()
    finally:
        connection.close()


def test_migration_runner_preserves_foreign_key_enforcement(tmp_path):
    database = tmp_path / "foreign-keys.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    try:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        connection.close()
