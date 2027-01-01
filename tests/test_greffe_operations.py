import sqlite3

import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.authentication import create_initial_administrator
from app.services.account_management import create_account
from app.services.greffe_operations import (
    GreffeOperationError, list_operations, register_operation,
)


PASSWORD = "MotDePasse-Securise-2027!"


def prepared(tmp_path):
    path = tmp_path / "operations.sqlite3"
    initialize_database(path)
    db = open_database(path)
    admin = create_initial_administrator(
        db, username="admin", display_name="Greffier principal", password=PASSWORD
    )
    clerk = create_account(
        db, actor_id=admin, username="greffier.test",
        display_name="Greffier test", password=PASSWORD, role_code="greffier"
    )
    facility, person, penal_file = new_id(), new_id(), new_id()
    db.execute(
        "INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)",
        (facility, "Établissement fictif", "civil", "2027-01-01T08:00:00Z"),
    )
    db.execute(
        "INSERT INTO persons(id,family_name,given_names,created_at) VALUES(?,?,?,?)",
        (person, "KASEREKA", "Jean", "2027-01-01T08:00:00Z"),
    )
    db.execute(
        """INSERT INTO penal_files(id,person_id,facility_id,local_file_reference,opened_at)
           VALUES(?,?,?,?,?)""",
        (penal_file, person, facility, "DOS-FICTIF-001", "2027-01-01T08:00:00Z"),
    )
    return db, admin, clerk, person, penal_file


def test_records_transfer_without_changing_legal_or_custody_state(tmp_path):
    db, admin, clerk, person, penal_file = prepared(tmp_path)
    try:
        before = dict(db.execute("SELECT * FROM penal_files WHERE id=?", (penal_file,)).fetchone())
        result = register_operation(
            db, actor_id=clerk, operation_type="transfer", penal_file_id=penal_file,
            occurred_at="2027-01-01T10:00:00+01:00",
            origin="Établissement fictif A", destination="Établissement fictif B",
            reference="ACTE-FICTIF-001", details="Mouvement déclaré dans le document fictif.",
            reason="Enregistrement d'un mouvement fictif", now="2027-01-01T10:05:00+01:00",
        )
        after = dict(db.execute("SELECT * FROM penal_files WHERE id=?", (penal_file,)).fetchone())
        assert result["person_id"] == person
        assert before == after
        assert db.execute("SELECT COUNT(*) FROM greffe_operations").fetchone()[0] == 1
        assert db.execute("SELECT action FROM audit_events WHERE entity_id=?", (result["id"],)).fetchone()[0] == "greffe_operation.transfer"
    finally:
        db.close()


def test_records_incident_and_archive_note(tmp_path):
    db, admin, clerk, person, penal_file = prepared(tmp_path)
    try:
        register_operation(
            db, actor_id=clerk, operation_type="incident", penal_file_id=penal_file,
            occurred_at="2027-01-01T11:00:00+01:00",
            details="Description factuelle fictive de l'incident.",
            reason="Inscription au registre des incidents",
        )
        register_operation(
            db, actor_id=admin, operation_type="archive", penal_file_id=penal_file,
            occurred_at="2027-01-01T12:00:00+01:00",
            destination="Armoire A / boîte 03", reference="ARCH-FICTIF-001",
            details="Classement d'une copie papier; aucune suppression.",
            reason="Traçabilité du classement",
        )
        rows = list_operations(db, actor_id=admin)
        assert [row["operation_type"] for row in rows] == ["archive", "incident"]
        assert db.execute("SELECT file_state FROM penal_files WHERE id=?", (penal_file,)).fetchone()[0] == "active"
    finally:
        db.close()


def test_rejects_transfer_without_both_locations_and_rolls_back(tmp_path):
    db, admin, clerk, person, penal_file = prepared(tmp_path)
    try:
        with pytest.raises(GreffeOperationError, match="origine"):
            register_operation(
                db, actor_id=clerk, operation_type="transfer", penal_file_id=penal_file,
                occurred_at="2027-01-01T10:00:00+01:00",
                origin="A", destination="", details="Mouvement fictif",
                reason="Test de validation",
            )
        assert db.execute("SELECT COUNT(*) FROM greffe_operations").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM audit_events WHERE entity_type='greffe_operation'").fetchone()[0] == 0
    finally:
        db.close()


def test_rejects_unknown_file_and_unauthorized_actor(tmp_path):
    db, admin, clerk, person, penal_file = prepared(tmp_path)
    try:
        with pytest.raises(GreffeOperationError, match="introuvable"):
            register_operation(
                db, actor_id=clerk, operation_type="incident", penal_file_id="unknown",
                occurred_at="2027-01-01T10:00:00+01:00", details="Fait fictif",
                reason="Test",
            )
        # The service has no UI trust: removing the grant blocks the operation.
        db.execute(
            """DELETE FROM role_permissions
               WHERE role_id=(SELECT id FROM roles WHERE role_code='greffier')
                 AND permission_id=(SELECT id FROM permissions WHERE permission_code='greffe_operation.incident')"""
        )
        with pytest.raises(GreffeOperationError, match="Missing permissions"):
            register_operation(
                db, actor_id=clerk, operation_type="incident", penal_file_id=penal_file,
                occurred_at="2027-01-01T10:00:00+01:00", details="Fait fictif",
                reason="Test",
            )
    finally:
        db.close()


def test_rejects_naive_timestamp_and_missing_audit_reason(tmp_path):
    db, admin, clerk, person, penal_file = prepared(tmp_path)
    try:
        with pytest.raises(GreffeOperationError, match="fuseau horaire"):
            register_operation(
                db, actor_id=clerk, operation_type="incident", penal_file_id=penal_file,
                occurred_at="2027-01-01T10:00:00", details="Fait fictif",
                reason="Test",
            )
        with pytest.raises(GreffeOperationError, match="motif"):
            register_operation(
                db, actor_id=clerk, operation_type="incident", penal_file_id=penal_file,
                occurred_at="2027-01-01T10:00:00+01:00", details="Fait fictif",
                reason=" ",
            )
        assert db.execute("SELECT COUNT(*) FROM greffe_operations").fetchone()[0] == 0
    finally:
        db.close()
