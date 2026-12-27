from datetime import datetime, timezone

import pytest

from app.database import initialize_database, open_database
from app.services.authentication import create_initial_administrator
from app.services.secure_document_storage import DocumentStorageError, SecureDocumentStorage


def prepare(tmp_path):
    path = tmp_path / "files.sqlite3"
    initialize_database(path)
    db = open_database(path)
    actor = create_initial_administrator(db, username="greffier", display_name="Greffier", password="MotDePasse-Securise-2026!")
    person = "person-test"
    db.execute("INSERT INTO persons(id,family_name,given_names,created_at,created_by) VALUES(?,?,?,?,?)",
               (person, "KABUYA", "Jean", datetime.now(timezone.utc).isoformat(), actor))
    return db, actor, person


def test_encrypted_document_round_trip(tmp_path):
    db, actor, person = prepare(tmp_path)
    storage = SecureDocumentStorage(tmp_path / "private", key_provider=lambda: bytes([75]) * 32)
    data = b"contenu confidentiel de test"
    try:
        doc = storage.store(db, actor_id=actor, person_id=person, category="Titre",
            original_filename="titre.pdf", content=data, mime_type="application/pdf",
            received_at="2026-12-27", document_date=None, reason="Ajout au dossier",
            now="2026-12-27T08:00:00+00:00")
        rel = db.execute("SELECT stored_relative_path FROM documents WHERE id=?", (doc,)).fetchone()[0]
        disk = (tmp_path / "private" / rel).read_bytes()
        assert data not in disk
        name, mime, restored = storage.open(db, actor_id=actor, document_id=doc)
        assert (name, mime, restored) == ("titre.pdf", "application/pdf", data)
    finally:
        db.close()


def test_tampered_file_is_rejected(tmp_path):
    db, actor, person = prepare(tmp_path)
    storage = SecureDocumentStorage(tmp_path / "private", key_provider=lambda: bytes([90]) * 32)
    try:
        doc = storage.store(db, actor_id=actor, person_id=person, category="Identité",
            original_filename="piece.jpg", content=b"image", mime_type="image/jpeg",
            received_at="2026-12-27", document_date=None, reason="Ajout au dossier",
            now="2026-12-27T08:00:00+00:00")
        rel = db.execute("SELECT stored_relative_path FROM documents WHERE id=?", (doc,)).fetchone()[0]
        target = tmp_path / "private" / rel
        raw = bytearray(target.read_bytes())
        raw[-1] ^= 1
        target.write_bytes(raw)
        with pytest.raises(DocumentStorageError):
            storage.open(db, actor_id=actor, document_id=doc)
    finally:
        db.close()
