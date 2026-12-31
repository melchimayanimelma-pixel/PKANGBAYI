"""Controlled registration and human verification of judicial documents/titles."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import PurePosixPath
from uuid import uuid4

from app.services.security import require_permissions, require_document_category_permission, AuthorizationError


class TitleWorkflowError(ValueError):
    """A document/title workflow rule was not satisfied."""


def _audit(connection, actor_id, action, entity_type, entity_id, reason, after_hash, now):
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    payload = {
        "id": str(uuid4()), "occurred_at_utc": now, "user_id": actor_id,
        "action": action, "entity_type": entity_type, "entity_id": entity_id,
        "reason": reason, "after_hash": after_hash, "previous_event_hash": previous_hash,
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    event_hash = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
        (id, occurred_at_utc, user_id, action, entity_type, entity_id, reason,
         after_hash, previous_event_hash, event_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (payload["id"], now, actor_id, action, entity_type, entity_id, reason,
         after_hash, previous_hash, event_hash),
    )


def register_document(connection: sqlite3.Connection, *, actor_id: str,
                      owner_entity_type: str, owner_entity_id: str,
                      document_category: str, original_filename: str,
                      stored_relative_path: str, mime_type: str | None,
                      size_bytes: int, sha256: str, received_at: str,
                      document_date: str | None, reason: str, now: str, medical_confidential: bool = False) -> str:
    """Register metadata for an already safely stored file; never accepts a UI permission list."""
    require_document_category_permission(connection, actor_id, document_category, "register", medical_confidential)
    if not reason.strip() or not original_filename.strip():
        raise TitleWorkflowError("Filename and audit reason are required")
    path = PurePosixPath(stored_relative_path.replace("\\\\", "/"))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise TitleWorkflowError("Document path must be a safe relative path")
    if size_bytes < 0 or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
        raise TitleWorkflowError("Invalid document size or SHA-256")
    document_id = str(uuid4())
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute(
            """INSERT INTO documents
            (id, owner_entity_type, owner_entity_id, document_category, original_filename,
             stored_relative_path, mime_type, size_bytes, sha256, received_at, document_date,
             uploaded_by, uploaded_at, verification_status, medical_confidential)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unverified', ?)""",
            (document_id, owner_entity_type, owner_entity_id, document_category,
             original_filename.strip(), path.as_posix(), mime_type, size_bytes, sha256.lower(),
             received_at, document_date, actor_id, now, 1 if medical_confidential else 0),
        )
        _audit(connection, actor_id, "document.register", "document", document_id,
               reason.strip(), sha256.lower(), now)
        connection.commit()
        return document_id
    except Exception:
        connection.rollback()
        raise


def verify_document(connection: sqlite3.Connection, *, document_id: str,
                    actor_id: str, decision: str, reason: str, now: str) -> None:
    require_permissions(connection, actor_id, {"document.verify"})
    if decision not in {"verified", "rejected"} or not reason.strip():
        raise TitleWorkflowError("A valid verification decision and reason are required")
    connection.execute("BEGIN IMMEDIATE")
    try:
        doc = connection.execute(
            "SELECT verification_status, uploaded_by, sha256, document_category, medical_confidential FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if doc is None:
            raise TitleWorkflowError("Document not found")
        require_document_category_permission(connection, actor_id, doc["document_category"], "verify", bool(doc["medical_confidential"]))
        if doc["uploaded_by"] == actor_id:
            raise TitleWorkflowError("The uploader cannot verify their own document")
        if doc["verification_status"] != "unverified":
            raise TitleWorkflowError("Only an unverified document can be reviewed")
        connection.execute(
            """UPDATE documents SET verification_status = ?, verified_by = ?, verified_at = ?
               WHERE id = ?""", (decision, actor_id, now, document_id)
        )
        _audit(connection, actor_id, "document." + decision, "document", document_id,
               reason.strip(), doc["sha256"], now)
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def create_detention_title(connection: sqlite3.Connection, *, actor_id: str,
                            person_id: str, source_document_id: str, title_type: str,
                            title_reference: str, issuing_authority: str,
                            issuing_office: str | None, issued_at: str | None,
                            received_at: str, valid_from: str | None,
                            valid_until: str | None, reason: str, now: str) -> str:
    require_permissions(connection, actor_id, {"detention_title.register"})
    if not all(x.strip() for x in (title_type, title_reference, issuing_authority, reason)):
        raise TitleWorkflowError("Title type, reference, authority and reason are required")
    if valid_from and valid_until and valid_until < valid_from:
        raise TitleWorkflowError("Title validity end precedes its start")
    connection.execute("BEGIN IMMEDIATE")
    try:
        person = connection.execute("SELECT id FROM persons WHERE id = ?", (person_id,)).fetchone()
        doc = connection.execute(
            "SELECT owner_entity_type, owner_entity_id, verification_status FROM documents WHERE id = ?",
            (source_document_id,),
        ).fetchone()
        if person is None or doc is None:
            raise TitleWorkflowError("Person or source document not found")
        if doc["verification_status"] != "verified":
            raise TitleWorkflowError("The source document must be verified first")
        if doc["owner_entity_type"] != "person" or doc["owner_entity_id"] != person_id:
            raise TitleWorkflowError("The source document is not attached to this person")
        title_id = str(uuid4())
        connection.execute(
            """INSERT INTO detention_titles
            (id, person_id, title_type, title_reference, issuing_authority, issuing_office,
             issued_at, received_at, valid_from, valid_until, title_status,
             source_document_id, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'to_verify', ?, ?, ?)""",
            (title_id, person_id, title_type.strip(), title_reference.strip(),
             issuing_authority.strip(), issuing_office, issued_at, received_at,
             valid_from, valid_until, source_document_id, actor_id, now),
        )
        _audit(connection, actor_id, "detention_title.register", "detention_title",
               title_id, reason.strip(), source_document_id, now)
        connection.commit()
        return title_id
    except Exception:
        connection.rollback()
        raise


def verify_detention_title(connection: sqlite3.Connection, *, title_id: str,
                           actor_id: str, decision: str, reason: str, now: str) -> None:
    require_permissions(connection, actor_id, {"detention_title.verify"})
    if decision not in {"confirmed", "contested", "cancelled_by_act"} or not reason.strip():
        raise TitleWorkflowError("A supported decision and reason are required")
    connection.execute("BEGIN IMMEDIATE")
    try:
        title = connection.execute(
            """SELECT t.title_status, t.created_by, t.source_document_id,
                      d.verification_status
               FROM detention_titles t JOIN documents d ON d.id = t.source_document_id
               WHERE t.id = ?""", (title_id,)
        ).fetchone()
        if title is None:
            raise TitleWorkflowError("Detention title not found")
        if title["created_by"] == actor_id:
            raise TitleWorkflowError("The title registrar cannot verify their own title")
        if title["title_status"] != "to_verify":
            raise TitleWorkflowError("Only a title awaiting verification can be reviewed")
        if title["verification_status"] != "verified":
            raise TitleWorkflowError("The source document is not verified")
        connection.execute(
            """UPDATE detention_titles SET title_status = ?, status_reason = ?,
               checked_by = ?, checked_at = ? WHERE id = ?""",
            (decision, reason.strip(), actor_id, now, title_id),
        )
        _audit(connection, actor_id, "detention_title." + decision, "detention_title",
               title_id, reason.strip(), title["source_document_id"], now)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
