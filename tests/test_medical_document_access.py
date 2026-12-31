import sqlite3
from pathlib import Path

import pytest

from app.database import initialize_database, open_database
from app.database.connection import MIGRATIONS_DIR
from app.services.authentication import create_initial_administrator
from app.services.account_management import create_account
from app.services.security import AuthorizationError, is_medical_document_category, user_permissions
from app.services.secure_document_storage import SecureDocumentStorage

PASSWORD = "MotDePasse-Securise-2026!"


def setup(tmp_path):
    path = tmp_path / "medical-docs.sqlite3"
    initialize_database(path)
    db = open_database(path)
    principal = create_initial_administrator(db, username="principal", display_name="Greffier principal", password=PASSWORD)
    clerk = create_account(db, actor_id=principal, username="greffier", display_name="Greffier", password=PASSWORD, role_code="greffier")
    db.execute("INSERT INTO persons(id,family_name,given_names,created_at,created_by) VALUES(?,?,?,?,?)",
               ("person-medical-test", "TEST", "Fictif", "2026-12-31T08:00:00Z", principal))
    storage = SecureDocumentStorage(tmp_path / "private", key_provider=lambda: b"K" * 32)
    return db, principal, clerk, storage


def test_medical_category_detection_is_accent_insensitive():
    assert is_medical_document_category("Certificat médical")
    assert is_medical_document_category("DOSSIER_SANTE")
    assert is_medical_document_category("Ordonnance")
    assert not is_medical_document_category("Décision judiciaire")


def test_greffier_role_has_no_medical_permissions(tmp_path):
    db, principal, clerk, _storage = setup(tmp_path)
    try:
        grants = user_permissions(db, clerk)
        assert "document.register" in grants and "document.view" in grants
        assert not any(code.startswith("document.medical.") for code in grants)
        assert {"document.medical.register", "document.medical.view", "document.medical.verify"} <= user_permissions(db, principal)
    finally:
        db.close()


def test_greffier_cannot_register_medical_document(tmp_path):
    db, _principal, clerk, storage = setup(tmp_path)
    try:
        with pytest.raises(AuthorizationError):
            storage.store(db, actor_id=clerk, person_id="person-medical-test", category="Certificat médical",
                          original_filename="certificat.pdf", content=b"faux document de test", mime_type="application/pdf",
                          received_at="2026-12-31", document_date=None, reason="Test fictif",
                          now="2026-12-31T08:10:00Z")
        assert db.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0
    finally:
        db.close()


def test_greffier_cannot_open_medical_document_even_with_general_view(tmp_path):
    db, principal, clerk, storage = setup(tmp_path)
    try:
        document_id = storage.store(db, actor_id=principal, person_id="person-medical-test", category="Dossier de santé",
                                    original_filename="sante.pdf", content=b"contenu medical fictif", mime_type="application/pdf",
                                    received_at="2026-12-31", document_date=None, reason="Test fictif",
                                    now="2026-12-31T08:10:00Z")
        with pytest.raises(AuthorizationError):
            storage.open(db, actor_id=clerk, document_id=document_id)
        name, mime, content = storage.open(db, actor_id=principal, document_id=document_id)
        assert (name, mime, content) == ("sante.pdf", "application/pdf", b"contenu medical fictif")
    finally:
        db.close()


def test_greffier_cannot_verify_medical_document(tmp_path):
    db, principal, clerk, storage = setup(tmp_path)
    try:
        document_id = storage.store(db, actor_id=principal, person_id="person-medical-test", category="Examen médical",
                                    original_filename="examen.pdf", content=b"examen fictif", mime_type="application/pdf",
                                    received_at="2026-12-31", document_date=None, reason="Test fictif",
                                    now="2026-12-31T08:10:00Z")
        from app.database.connection import new_id
        from app.services.title_workflow import verify_document
        verify_permission = db.execute(
            "SELECT id FROM permissions WHERE permission_code='document.verify'"
        ).fetchone()["id"]
        clerk_role = db.execute("SELECT role_id FROM user_roles WHERE user_id=?", (clerk,)).fetchone()[0]
        db.execute("INSERT OR IGNORE INTO role_permissions(role_id,permission_id) VALUES(?,?)",
                   (clerk_role, verify_permission))
        with pytest.raises(AuthorizationError, match="document.medical.verify"):
            verify_document(db, document_id=document_id, actor_id=clerk, decision="verified",
                            reason="Test", now="2026-12-31T08:20:00Z")
    finally:
        db.close()


def test_default_role_setup_restores_medical_grants_for_existing_principal(tmp_path):
    from app.services.account_management import ensure_default_roles
    db, principal, _clerk, _storage = setup(tmp_path)
    try:
        db.execute(
            "DELETE FROM role_permissions WHERE permission_id IN "
            "(SELECT id FROM permissions WHERE permission_code LIKE 'document.medical.%') "
            "AND role_id IN (SELECT role_id FROM user_roles WHERE user_id=?)", (principal,)
        )
        ensure_default_roles(db)
        grants = user_permissions(db, principal)
        assert {"document.medical.register", "document.medical.view", "document.medical.verify"} <= grants
    finally:
        db.close()


def test_migration_grants_medical_permissions_to_existing_principal(tmp_path):
    path = tmp_path / "legacy-medical.sqlite3"
    db = sqlite3.connect(path)
    try:
        db.executescript((MIGRATIONS_DIR / "0001_initial.sql").read_text(encoding="utf-8"))
        db.executescript((MIGRATIONS_DIR / "0002_import_history.sql").read_text(encoding="utf-8"))
        db.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
        db.executemany("INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                       [(1, "2026-01-01"), (2, "2026-01-01")])
        db.execute("INSERT INTO user_accounts(id,username,password_hash,display_name,created_at) VALUES(?,?,?,?,?)",
                   ("legacy-admin", "legacy", "test-hash", "Greffier principal", "2026-01-01"))
        db.execute("INSERT INTO roles(id,role_code,role_name) VALUES(?,?,?)",
                   ("legacy-role", "greffier_principal", "Greffier principal"))
        db.execute("INSERT INTO user_roles(user_id,role_id) VALUES(?,?)", ("legacy-admin", "legacy-role"))
        db.execute("INSERT INTO user_accounts(id,username,password_hash,display_name,created_at) VALUES(?,?,?,?,?)",
                   ("legacy-clerk", "legacy-clerk", "test-hash", "Greffier", "2026-01-01"))
        db.execute("INSERT INTO roles(id,role_code,role_name) VALUES(?,?,?)",
                   ("legacy-clerk-role", "greffier", "Greffier"))
        db.execute("INSERT INTO user_roles(user_id,role_id) VALUES(?,?)",
                   ("legacy-clerk", "legacy-clerk-role"))
        db.commit()
    finally:
        db.close()
    initialize_database(path)
    migrated = open_database(path)
    try:
        grants = user_permissions(migrated, "legacy-admin")
        assert {"document.medical.register", "document.medical.view", "document.medical.verify"} <= grants
        assert "judicial_case.import" in grants
        clerk_grants = user_permissions(migrated, "legacy-clerk")
        assert "judicial_case.import" in clerk_grants
        assert not any(code.startswith("document.medical.") for code in clerk_grants)
    finally:
        migrated.close()



def test_explicit_medical_confidentiality_protects_generic_category(tmp_path):
    db, principal, clerk, storage = setup(tmp_path)
    try:
        document_id = storage.store(
            db, actor_id=principal, person_id="person-medical-test",
            category="Autre pièce", medical_confidential=True,
            original_filename="piece-confidentielle.pdf",
            content=b"donnees de sante fictives", mime_type="application/pdf",
            received_at="2026-12-31", document_date=None, reason="Test fictif",
            now="2026-12-31T08:10:00Z",
        )
        with pytest.raises(AuthorizationError, match="document.medical.view"):
            storage.open(db, actor_id=clerk, document_id=document_id)

        from app.services.title_workflow import verify_document
        verify_permission = db.execute(
            "SELECT id FROM permissions WHERE permission_code='document.verify'"
        ).fetchone()["id"]
        clerk_role = db.execute(
            "SELECT role_id FROM user_roles WHERE user_id=?", (clerk,)
        ).fetchone()[0]
        db.execute(
            "INSERT OR IGNORE INTO role_permissions(role_id,permission_id) VALUES(?,?)",
            (clerk_role, verify_permission),
        )
        with pytest.raises(AuthorizationError, match="document.medical.verify"):
            verify_document(
                db, document_id=document_id, actor_id=clerk, decision="verified",
                reason="Contrôle fictif", now="2026-12-31T08:20:00Z",
            )
        assert storage.open(db, actor_id=principal, document_id=document_id)[2] == b"donnees de sante fictives"
    finally:
        db.close()
