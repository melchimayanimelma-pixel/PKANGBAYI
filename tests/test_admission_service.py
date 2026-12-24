import sqlite3

import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.admission import AdmissionError, REQUIRED_PERMISSIONS, finalize_admission


def seeded_database(tmp_path):
    database = tmp_path / "admission.sqlite3"
    initialize_database(database)
    connection = open_database(database)
    facility, person, penal_file, document, title, actor = [new_id() for _ in range(6)]
    connection.execute(
        """INSERT INTO facilities(id, official_name, facility_type, created_at)
           VALUES (?, 'Établissement fictif', 'civil', '2026-12-24T08:00:00Z')""",
        (facility,),
    )
    connection.execute(
        """INSERT INTO persons(id, family_name, given_names, created_at)
           VALUES (?, 'KASEREKA', 'Jean', '2026-12-24T08:00:00Z')""",
        (person,),
    )
    connection.execute(
        """INSERT INTO penal_files
           (id, person_id, facility_id, local_file_reference, opened_at)
           VALUES (?, ?, ?, 'DOS-001', '2026-12-24T08:00:00Z')""",
        (penal_file, person, facility),
    )
    connection.execute(
        """INSERT INTO documents
           (id, owner_entity_type, owner_entity_id, document_category, original_filename,
            stored_relative_path, size_bytes, sha256, received_at, uploaded_at,
            verification_status)
           VALUES (?, 'detention_title', ?, 'titre_detention', 'titre-fictif.pdf',
                   'documents/fictif-001.bin', 128, ?, '2026-12-24T08:00:00Z',
                   '2026-12-24T08:00:00Z', 'verified')""",
        (document, title, "a" * 64),
    )
    connection.execute(
        """INSERT INTO detention_titles
           (id, person_id, title_type, title_reference, issuing_authority,
            received_at, valid_from, valid_until, title_status, source_document_id, created_at)
           VALUES (?, ?, 'mandat fictif', 'REF-001', 'Autorité judiciaire fictive',
                   '2026-12-24T08:00:00Z', '2026-12-01', '2027-01-31',
                   'confirmed', ?, '2026-12-24T08:00:00Z')""",
        (title, person, document),
    )
    connection.execute(
        """INSERT INTO user_accounts
           (id, username, password_hash, display_name, created_at)
           VALUES (?, 'greffier-test', 'not-a-real-password-hash', 'Greffier test',
                   '2026-12-24T08:00:00Z')""",
        (actor,),
    )
    role = new_id()
    connection.execute("INSERT INTO roles(id, role_code, role_name) VALUES (?, 'greffier_test', 'Greffier test')", (role,))
    connection.execute("INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)", (actor, role))
    permission_ids = {}
    for code in REQUIRED_PERMISSIONS:
        pid = new_id()
        permission_ids[code] = pid
        connection.execute("INSERT INTO permissions(id, permission_code, description) VALUES (?, ?, ?)", (pid, code, code))
        connection.execute("INSERT INTO role_permissions(role_id, permission_id) VALUES (?, ?)", (role, pid))
    return connection, facility, person, penal_file, title, actor, role, permission_ids


def perform(connection, facility, person, penal_file, title, actor, **overrides):
    values = {
        "facility_id": facility,
        "person_id": person,
        "penal_file_id": penal_file,
        "detention_title_id": title,
        "actor_id": actor,
        "admitted_at": "2026-12-24T09:00:00+01:00",
        "admission_authority": "Autorité judiciaire fictive",
        "reason": "Test avec données fictives",
        "now": "2026-12-24T09:05:00+01:00",
    }
    values.update(overrides)
    return finalize_admission(connection, **values)


def test_finalizes_admission_and_assigns_number(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        result = perform(connection, facility, person, penal_file, title, actor)
        assert result["register_number"] == 1
        assert result["status"] == "registered"
        assert connection.execute("SELECT COUNT(*) FROM case_events").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 1
    finally:
        connection.close()


def test_rejects_unverified_title_without_consuming_number(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        connection.execute(
            "UPDATE detention_titles SET title_status = 'to_verify' WHERE id = ?", (title,)
        )
        with pytest.raises(AdmissionError, match="human-verified"):
            perform(connection, facility, person, penal_file, title, actor)
        row = connection.execute(
            "SELECT next_value FROM number_sequences WHERE facility_id = ?", (facility,)
        ).fetchone()
        assert row is None
    finally:
        connection.close()


def test_rejects_missing_permission(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        connection.execute("DELETE FROM role_permissions WHERE role_id = ? AND permission_id = ?",
                           (role, permission_ids["committal.register"]))
        with pytest.raises(AdmissionError, match="Missing permissions"):
            perform(connection, facility, person, penal_file, title, actor)
    finally:
        connection.close()


def test_rejects_expired_title(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        with pytest.raises(AdmissionError, match="expired"):
            perform(connection, facility, person, penal_file, title, actor,
                    admitted_at="2027-02-01T09:00:00+01:00")
    finally:
        connection.close()


def test_prevents_duplicate_active_committal(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        perform(connection, facility, person, penal_file, title, actor)
        with pytest.raises(AdmissionError, match="already exists"):
            perform(connection, facility, person, penal_file, title, actor)
    finally:
        connection.close()


def test_failed_admission_rolls_back_all_writes(tmp_path):
    connection, facility, person, penal_file, title, actor, role, permission_ids = seeded_database(tmp_path)
    try:
        with pytest.raises(AdmissionError):
            perform(connection, facility, person, penal_file, title, actor, reason=" ")
        assert connection.execute("SELECT COUNT(*) FROM committal_records").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 0
    finally:
        connection.close()
