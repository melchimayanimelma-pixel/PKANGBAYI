"""Admission workflow: register a person only against a verified, documented title.

This service deliberately does not decide whether a judicial title is legally valid.
That verification is a human action represented by detention_titles.title_status.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import date, datetime, timezone
from uuid import uuid4

from app.services.security import require_permissions, AuthorizationError


class AdmissionError(ValueError):
    """Raised when the admission workflow's business rules are not satisfied."""


REQUIRED_PERMISSIONS = {
    "person.view",
    "committal.register",
    "detention_title.view",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_instant(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise AdmissionError(f"Invalid ISO-8601 value for {field}") from exc
    if parsed.tzinfo is None:
        raise AdmissionError(f"{field} must include a timezone offset")
    return parsed


def _hash_payload(payload: dict) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _append_audit(
    connection: sqlite3.Connection,
    *,
    actor_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    reason: str,
    after_hash: str,
    occurred_at: str,
) -> None:
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    event_id = str(uuid4())
    event_payload = {
        "id": event_id,
        "occurred_at_utc": occurred_at,
        "user_id": actor_id,
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "reason": reason,
        "after_hash": after_hash,
        "previous_event_hash": previous_hash,
    }
    event_hash = _hash_payload(event_payload)
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id, reason,
            after_hash, previous_event_hash, event_hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            event_id, occurred_at, actor_id, action, entity_type, entity_id,
            reason, after_hash, previous_hash, event_hash,
        ),
    )


def finalize_admission(
    connection: sqlite3.Connection,
    *,
    facility_id: str,
    person_id: str,
    penal_file_id: str,
    detention_title_id: str,
    actor_id: str,
    admitted_at: str,
    admission_authority: str,
    reason: str,
    now: str | None = None,
) -> dict:
    """Atomically create a committal record, event, and audit event.

    Permissions are resolved from local account-role-permission tables.
    The UI cannot supply or override them. A title must already be human-verified.
    """
    if not reason.strip():
        raise AdmissionError("A reason/context is required for the audit trail")
    if not admission_authority.strip():
        raise AdmissionError("The admission authority must be recorded")

    admitted_dt = _parse_instant(admitted_at, "admitted_at")
    timestamp = now or _utc_now()
    registered_dt = _parse_instant(timestamp, "now")

    try:
        require_permissions(connection, actor_id, REQUIRED_PERMISSIONS)
    except AuthorizationError as exc:
        raise AdmissionError(str(exc)) from exc

    connection.execute("BEGIN IMMEDIATE")
    try:
        actor = connection.execute(
            "SELECT id, active FROM user_accounts WHERE id = ?", (actor_id,)
        ).fetchone()
        if actor is None or actor["active"] != 1:
            raise AdmissionError("The acting user does not exist or is inactive")

        facility = connection.execute(
            "SELECT id, active FROM facilities WHERE id = ?", (facility_id,)
        ).fetchone()
        if facility is None or facility["active"] != 1:
            raise AdmissionError("The prison facility does not exist or is inactive")

        person = connection.execute(
            "SELECT id, family_name, given_names FROM persons WHERE id = ?", (person_id,)
        ).fetchone()
        if person is None:
            raise AdmissionError("Person not found")

        penal_file = connection.execute(
            """SELECT id, person_id, facility_id, file_state
               FROM penal_files WHERE id = ?""",
            (penal_file_id,),
        ).fetchone()
        if (
            penal_file is None
            or penal_file["person_id"] != person_id
            or penal_file["facility_id"] != facility_id
            or penal_file["file_state"] != "active"
        ):
            raise AdmissionError("The active penal file does not match this person and facility")

        title = connection.execute(
            """SELECT id, person_id, title_status, valid_from, valid_until,
                      source_document_id, title_reference, title_type
               FROM detention_titles WHERE id = ?""",
            (detention_title_id,),
        ).fetchone()
        if title is None or title["person_id"] != person_id:
            raise AdmissionError("The detention title does not belong to this person")
        if title["title_status"] != "confirmed":
            raise AdmissionError("The detention title has not been human-verified")

        source = connection.execute(
            """SELECT id, verification_status FROM documents WHERE id = ?""",
            (title["source_document_id"],),
        ).fetchone()
        if source is None or source["verification_status"] != "verified":
            raise AdmissionError("The source document is missing or not verified")

        admission_day = admitted_dt.date()
        if title["valid_from"] and admission_day < date.fromisoformat(title["valid_from"]):
            raise AdmissionError("The admission date is earlier than the title's validity")
        if title["valid_until"] and admission_day > date.fromisoformat(title["valid_until"]):
            raise AdmissionError("The title has expired before the admission date")

        duplicate = connection.execute(
            """SELECT id FROM committal_records
               WHERE facility_id = ? AND person_id = ?
                 AND status IN ('registered', 'corrected') LIMIT 1""",
            (facility_id, person_id),
        ).fetchone()
        if duplicate:
            raise AdmissionError("An active committal record already exists for this person")

        sequence = connection.execute(
            """SELECT next_value FROM number_sequences
               WHERE facility_id = ? AND sequence_name = 'committal'""",
            (facility_id,),
        ).fetchone()
        if sequence is None:
            register_number = 1
            connection.execute(
                """INSERT INTO number_sequences
                   (facility_id, sequence_name, next_value, updated_at)
                   VALUES (?, 'committal', 2, ?)""",
                (facility_id, timestamp),
            )
        else:
            register_number = int(sequence["next_value"])
            connection.execute(
                """UPDATE number_sequences SET next_value = ?, updated_at = ?
                   WHERE facility_id = ? AND sequence_name = 'committal'""",
                (register_number + 1, timestamp, facility_id),
            )

        record_id = str(uuid4())
        snapshot = {
            "register_number": register_number,
            "family_name": person["family_name"],
            "given_names": person["given_names"],
            "title_reference": title["title_reference"],
            "title_type": title["title_type"],
            "admitted_at": admitted_dt.isoformat(),
            "registered_at": registered_dt.isoformat(),
            "admission_authority": admission_authority.strip(),
        }
        snapshot_json = json.dumps(snapshot, ensure_ascii=False, sort_keys=True)
        connection.execute(
            """INSERT INTO committal_records
               (id, facility_id, person_id, penal_file_id, detention_title_id,
                register_number, admitted_at, registered_at, admission_authority,
                admission_operator_id, status, register_entry_snapshot, created_at, created_by)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'registered', ?, ?, ?)""",
            (
                record_id, facility_id, person_id, penal_file_id, detention_title_id,
                register_number, admitted_dt.isoformat(), registered_dt.isoformat(),
                admission_authority.strip(), actor_id, snapshot_json, timestamp, actor_id,
            ),
        )
        event_id = str(uuid4())
        connection.execute(
            """INSERT INTO case_events
               (id, penal_file_id, person_id, event_type, occurred_at, recorded_at,
                description_neutral, recorded_by, verified_by)
               VALUES (?, ?, ?, 'admission_registered', ?, ?, ?, ?, ?)""",
            (
                event_id, penal_file_id, person_id, admitted_dt.isoformat(), timestamp,
                f"Inscription au registre d'écrou n° {register_number}",
                actor_id, None,
            ),
        )
        _append_audit(
            connection,
            actor_id=actor_id,
            action="committal.register",
            entity_type="committal_record",
            entity_id=record_id,
            reason=reason.strip(),
            after_hash=_hash_payload(snapshot),
            occurred_at=timestamp,
        )
        connection.commit()
        return {
            "id": record_id,
            "register_number": register_number,
            "status": "registered",
            "snapshot": snapshot,
        }
    except Exception:
        connection.rollback()
        raise
