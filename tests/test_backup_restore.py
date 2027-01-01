import os

import pytest

from app.database import initialize_database, open_database
from app.services.backup_restore import BackupError, create_backup, restore_backup


def test_backup_restore_database_and_document_vault(tmp_path):
    database = tmp_path / "data" / "pkangbayi.sqlite3"
    vault = tmp_path / "data" / "pkangbayi_documents"
    initialize_database(database)
    db = open_database(database)
    try:
        db.execute("INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES('f1','Test','civil','2026-01-01')")
    finally:
        db.close()
    (vault / "documents").mkdir(parents=True)
    (vault / "documents" / "sample.pkdoc").write_bytes(b"encrypted-document-fixture")
    key = b"k" * 32
    backup = tmp_path / "usb" / "pkangbayi.pkb"
    created = create_backup(database, vault, backup, "MotDePasse-Sauvegarde-2026", key_provider=lambda: key)
    assert created["size_bytes"] > 0

    db = open_database(database)
    try:
        db.execute("DELETE FROM facilities WHERE id='f1'")
    finally:
        db.close()
    (vault / "documents" / "sample.pkdoc").unlink()

    restored = restore_backup(
        backup, database, vault, "MotDePasse-Sauvegarde-2026",
        key_protector=lambda raw: b"TEST-WRAPPED:" + raw,
    )
    assert restored["database_sha256"]
    db = open_database(database)
    try:
        assert db.execute("SELECT official_name FROM facilities WHERE id='f1'").fetchone()[0] == "Test"
    finally:
        db.close()
    assert (vault / "documents" / "sample.pkdoc").read_bytes() == b"encrypted-document-fixture"
    assert (vault / "document-key.dpapi").read_bytes() == b"TEST-WRAPPED:" + key


def test_backup_rejects_short_password(tmp_path):
    database = tmp_path / "db.sqlite3"
    initialize_database(database)
    try:
        create_backup(database, tmp_path / "vault", tmp_path / "backup.pkb", "short",
                      key_provider=lambda: b"x" * 32)
        assert False, "Expected short password to be rejected"
    except BackupError:
        pass


def test_restore_rejects_wrong_password_without_touching_existing_data(tmp_path):
    database = tmp_path / "db.sqlite3"
    vault = tmp_path / "vault"
    initialize_database(database)
    (vault / "documents").mkdir(parents=True)
    original = database.read_bytes()
    backup = tmp_path / "backup.pkb"
    create_backup(database, vault, backup, "MotDePasse-Sauvegarde-2026",
                  key_provider=lambda: b"x" * 32)
    try:
        restore_backup(backup, database, vault, "Mauvais-Mot-De-Passe",
                       key_protector=lambda raw: b"wrapped" + raw)
        assert False, "Expected wrong password to be rejected"
    except BackupError:
        pass
    assert database.read_bytes() == original

def test_backup_rejects_database_symlink_before_resolving_path(tmp_path):
    database = tmp_path / "real.sqlite3"
    initialize_database(database)
    alias = tmp_path / "alias.sqlite3"
    try:
        alias.symlink_to(database)
    except (OSError, NotImplementedError):
        pytest.skip("La création de liens symboliques n'est pas autorisée sur cet environnement.")
    with pytest.raises(BackupError, match="lien symbolique"):
        create_backup(
            alias, tmp_path / "vault", tmp_path / "backup.pkb",
            "MotDePasse-Sauvegarde-2026", key_provider=lambda: b"x" * 32,
        )


@pytest.mark.skipif(os.name != "nt", reason="DPAPI est uniquement disponible sous Windows")
def test_restore_reprotects_document_key_with_current_windows_profile(tmp_path):
    from app.services.secure_document_storage import _dpapi_unprotect

    database = tmp_path / "data" / "pkangbayi.sqlite3"
    vault = tmp_path / "data" / "pkangbayi_documents"
    initialize_database(database)
    key = b"p" * 32
    backup = tmp_path / "usb" / "portable.pkb"
    create_backup(
        database, vault, backup, "MotDePasse-Sauvegarde-2027",
        key_provider=lambda: key,
    )
    restore_backup(backup, database, vault, "MotDePasse-Sauvegarde-2027")
    protected = (vault / "document-key.dpapi").read_bytes()
    assert _dpapi_unprotect(protected) == key
