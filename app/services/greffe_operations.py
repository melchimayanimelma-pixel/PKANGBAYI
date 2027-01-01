"""Controlled register for movements, incidents and archival notes.

This module records facts supplied by greffe staff. It never changes custody,
facility, detention status, titles, committal records or judicial decisions.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from app.services.security import AuthorizationError, require_permissions

TYPE_PERMISSIONS = {
    "transfer": "greffe_operation.transfer",
    "incident": "greffe_operation.incident",
    "archive": "greffe_operation.archive",
}


class GreffeOperationError(ValueError):
    """Invalid or inconsistent greffe operation."""


def _instant(value: str, field: str) -> str:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise GreffeOperationError(f"Date invalide pour {field}; utilisez ISO 8601.") from exc
    if parsed.tzinfo is None:
        raise GreffeOperationError(f"La date {field} doit comporter un fuseau horaire.")
    return parsed.astimezone(timezone.utc).isoformat()


def _append_audit(connection: sqlite3.Connection, *, actor_id: str,
                  operation_id: str, operation_type: str, reason: str,
                  timestamp: str, payload: dict) -> None:
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    event_id = str(uuid4())
    after_hash = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    audit_payload = {
        "id": event_id, "occurred_at_utc": timestamp, "user_id": actor_id,
        "action": "greffe_operation." + operation_type,
        "entity_type": "greffe_operation", "entity_id": operation_id,
        "reason": reason, "after_hash": after_hash,
        "previous_event_hash": previous_hash,
    }
    digest = hashlib.sha256(
        json.dumps(audit_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id,
            reason, after_hash, previous_event_hash, event_hash)
           VALUES (?, ?, ?, ?, 'greffe_operation', ?, ?, ?, ?, ?)""",
        (event_id, timestamp, actor_id, audit_payload["action"], operation_id,
         reason, after_hash, previous_hash, digest),
    )


def register_operation(connection: sqlite3.Connection, *, actor_id: str,
                       operation_type: str, penal_file_id: str,
                       occurred_at: str, details: str, reason: str,
                       reference: str = "", origin: str = "",
                       destination: str = "", source_document_id: str | None = None,
                       now: str | None = None) -> dict:
    """Record an evidenced operation without making a legal or custody decision."""
    if operation_type not in TYPE_PERMISSIONS:
        raise GreffeOperationError("Type d'opération non pris en charge.")
    details = str(details or "").strip()
    reason = str(reason or "").strip()
    if not details:
        raise GreffeOperationError("La description factuelle est obligatoire.")
    if not reason:
        raise GreffeOperationError("Le motif de traçabilité est obligatoire.")
    if operation_type == "transfer" and (not str(origin).strip() or not str(destination).strip()):
        raise GreffeOperationError("Un mouvement doit préciser le lieu d'origine et le lieu de destination.")
    if operation_type == "archive" and not str(destination).strip():
        raise GreffeOperationError("L'emplacement ou la référence d'archive est obligatoire.")
    occurred = _instant(occurred_at, "l'événement")
    recorded = _instant(now or datetime.now(timezone.utc).isoformat(), "l'enregistrement")
    required = {"greffe_operation.view", TYPE_PERMISSIONS[operation_type]}

    try:
        require_permissions(connection, actor_id, required)
    except AuthorizationError as exc:
        raise GreffeOperationError(str(exc)) from exc

    operation_id = str(uuid4())
    connection.execute("BEGIN IMMEDIATE")
    try:
        # Re-check permissions after acquiring the write lock.
        try:
            require_permissions(connection, actor_id, required)
        except AuthorizationError as exc:
            raise GreffeOperationError(str(exc)) from exc

        file_row = connection.execute(
            """SELECT pf.id, pf.person_id
               FROM penal_files pf WHERE pf.id=?""", (penal_file_id,)
        ).fetchone()
        if file_row is None:
            raise GreffeOperationError("Le dossier individuel sélectionné est introuvable.")

        if source_document_id:
            document = connection.execute(
                """SELECT id, owner_entity_type, owner_entity_id
                   FROM documents WHERE id=?""", (source_document_id,)
            ).fetchone()
            if document is None or not (
                (document["owner_entity_type"] == "penal_file" and document["owner_entity_id"] == penal_file_id)
                or (document["owner_entity_type"] == "person" and document["owner_entity_id"] == file_row["person_id"])
            ):
                raise GreffeOperationError("La pièce justificative ne correspond pas à la personne ou au dossier choisi.")

        payload = {
            "id": operation_id, "operation_type": operation_type,
            "person_id": file_row["person_id"], "penal_file_id": penal_file_id,
            "occurred_at": occurred, "reference": str(reference or "").strip(),
            "origin": str(origin or "").strip(), "destination": str(destination or "").strip(),
            "details": details, "source_document_id": source_document_id,
        }
        connection.execute(
            """INSERT INTO greffe_operations
               (id, operation_type, person_id, penal_file_id, occurred_at, recorded_at,
                reference, origin, destination, details, source_document_id, recorded_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (operation_id, operation_type, file_row["person_id"], penal_file_id,
             occurred, recorded, payload["reference"], payload["origin"],
             payload["destination"], details, source_document_id, actor_id),
        )
        _append_audit(connection, actor_id=actor_id, operation_id=operation_id,
                       operation_type=operation_type, reason=reason,
                       timestamp=recorded, payload=payload)
        connection.commit()
        return payload | {"recorded_at": recorded, "recorded_by": actor_id}
    except Exception:
        connection.rollback()
        raise


def list_operations(connection: sqlite3.Connection, *, actor_id: str,
                    operation_type: str | None = None,
                    penal_file_id: str | None = None) -> list[dict]:
    try:
        require_permissions(connection, actor_id, {"greffe_operation.view"})
    except AuthorizationError as exc:
        raise GreffeOperationError(str(exc)) from exc
    if operation_type is not None and operation_type not in TYPE_PERMISSIONS:
        raise GreffeOperationError("Filtre de type invalide.")
    clauses, params = [], []
    if operation_type:
        clauses.append("o.operation_type=?")
        params.append(operation_type)
    if penal_file_id:
        clauses.append("o.penal_file_id=?")
        params.append(penal_file_id)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = connection.execute(
        """SELECT o.*, p.family_name, p.given_names, pf.local_file_reference,
                  u.display_name AS recorded_by_name
           FROM greffe_operations o
           JOIN persons p ON p.id=o.person_id
           JOIN penal_files pf ON pf.id=o.penal_file_id
           JOIN user_accounts u ON u.id=o.recorded_by""" + where +
        " ORDER BY o.occurred_at DESC, o.recorded_at DESC",
        params,
    ).fetchall()
    return [dict(row) for row in rows]
