import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.title_workflow import (
    TitleWorkflowError, register_document, verify_document,
    create_detention_title, verify_detention_title,
)


def setup_db(tmp_path):
    path = tmp_path / "titles.sqlite3"
    initialize_database(path)
    db = open_database(path)
    person, uploader, reviewer = new_id(), new_id(), new_id()
    db.execute("INSERT INTO persons(id, family_name, created_at) VALUES (?, 'TEST', '2026-12-24T08:00:00Z')", (person,))
    for uid, username in ((uploader, "uploader"), (reviewer, "reviewer")):
        db.execute("INSERT INTO user_accounts(id, username, password_hash, display_name, created_at) VALUES (?, ?, 'test-hash', ?, '2026-12-24T08:00:00Z')", (uid, username, username))
    permissions = ["document.register", "document.verify", "detention_title.register", "detention_title.verify"]
    roles = {}
    for uid, suffix in ((uploader, "u"), (reviewer, "r")):
        role = new_id()
        roles[uid] = role
        db.execute("INSERT INTO roles(id, role_code, role_name) VALUES (?, ?, ?)", (role, "role_" + suffix, "Role " + suffix))
        db.execute("INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)", (uid, role))
    for code in permissions:
        pid = new_id()
        db.execute("INSERT INTO permissions(id, permission_code, description) VALUES (?, ?, ?)", (pid, code, code))
        db.execute("INSERT INTO role_permissions(role_id, permission_id) VALUES (?, ?)", (roles[uploader], pid))
        db.execute("INSERT INTO role_permissions(role_id, permission_id) VALUES (?, ?)", (roles[reviewer], pid))
    return db, person, uploader, reviewer


def test_document_and_title_require_separate_human_verification(tmp_path):
    db, person, uploader, reviewer = setup_db(tmp_path)
    try:
        doc = register_document(
            db, actor_id=uploader, owner_entity_type="person", owner_entity_id=person,
            document_category="titre_detention", original_filename="mandat.pdf",
            stored_relative_path="documents/ab12.bin", mime_type="application/pdf",
            size_bytes=512, sha256="a" * 64, received_at="2026-12-24",
            document_date="2026-12-20", reason="Réception fictive",
            now="2026-12-24T08:00:00Z",
        )
        with pytest.raises(TitleWorkflowError, match="uploader"):
            verify_document(db, document_id=doc, actor_id=uploader, decision="verified",
                            reason="Contrôle", now="2026-12-24T08:10:00Z")
        verify_document(db, document_id=doc, actor_id=reviewer, decision="verified",
                        reason="Pièce comparée", now="2026-12-24T08:15:00Z")
        title = create_detention_title(
            db, actor_id=uploader, person_id=person, source_document_id=doc,
            title_type="mandat fictif", title_reference="REF-TEST",
            issuing_authority="Autorité fictive", issuing_office=None,
            issued_at="2026-12-20", received_at="2026-12-24",
            valid_from="2026-12-20", valid_until="2027-01-20",
            reason="Saisie des mentions", now="2026-12-24T08:20:00Z",
        )
        assert db.execute("SELECT title_status FROM detention_titles WHERE id = ?", (title,)).fetchone()[0] == "to_verify"
        with pytest.raises(TitleWorkflowError, match="cannot verify their own"):
            verify_detention_title(db, title_id=title, actor_id=uploader,
                                   decision="confirmed", reason="Vérification",
                                   now="2026-12-24T08:30:00Z")
        verify_detention_title(db, title_id=title, actor_id=reviewer,
                               decision="confirmed", reason="Acte contrôlé",
                               now="2026-12-24T08:35:00Z")
        assert db.execute("SELECT title_status FROM detention_titles WHERE id = ?", (title,)).fetchone()[0] == "confirmed"
        assert db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 4
    finally:
        db.close()


def test_document_path_traversal_is_rejected(tmp_path):
    db, person, uploader, _ = setup_db(tmp_path)
    try:
        with pytest.raises(TitleWorkflowError, match="relative path"):
            register_document(
                db, actor_id=uploader, owner_entity_type="person", owner_entity_id=person,
                document_category="titre", original_filename="x.pdf",
                stored_relative_path="../outside.pdf", mime_type="application/pdf",
                size_bytes=10, sha256="b" * 64, received_at="2026-12-24",
                document_date=None, reason="Test", now="2026-12-24T08:00:00Z",
            )
    finally:
        db.close()


def test_unverified_document_cannot_be_used_for_title(tmp_path):
    db, person, uploader, _ = setup_db(tmp_path)
    try:
        doc = register_document(
            db, actor_id=uploader, owner_entity_type="person", owner_entity_id=person,
            document_category="titre", original_filename="x.pdf",
            stored_relative_path="documents/x.bin", mime_type=None,
            size_bytes=10, sha256="c" * 64, received_at="2026-12-24",
            document_date=None, reason="Réception", now="2026-12-24T08:00:00Z",
        )
        with pytest.raises(TitleWorkflowError, match="must be verified"):
            create_detention_title(
                db, actor_id=uploader, person_id=person, source_document_id=doc,
                title_type="mandat", title_reference="REF-X",
                issuing_authority="Autorité", issuing_office=None, issued_at=None,
                received_at="2026-12-24", valid_from=None, valid_until=None,
                reason="Saisie", now="2026-12-24T08:10:00Z",
            )
    finally:
        db.close()
