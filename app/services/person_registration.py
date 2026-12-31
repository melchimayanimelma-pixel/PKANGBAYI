from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from app.database.connection import new_id
from app.services.security import AuthorizationError, require_permissions


class PersonRegistrationError(ValueError):
    pass


def register_person_and_file(
    connection: sqlite3.Connection, *, facility_id: str, family_name: str,
    file_reference: str, opened_at: str, reason: str, given_names: str = "",
    other_names: str = "", aliases: str = "", date_of_birth: str | None = None,
    date_of_birth_precision: str = "unknown", place_of_birth: str = "",
    sex_as_recorded: str = "", nationality: str = "", occupation: str = "",
    usual_residence: str = "", origin_commune: str = "", actor_id: str | None = None,
) -> tuple[str, str]:
    required = {"family_name": family_name, "file_reference": file_reference,
                "opened_at": opened_at, "reason": reason}
    missing = [key for key, value in required.items() if not value or not value.strip()]
    if missing:
        raise PersonRegistrationError("Champs obligatoires manquants : " + ", ".join(missing))
    if not actor_id:
        raise PersonRegistrationError("Une session authentifiée du greffe est obligatoire.")
    try:
        require_permissions(connection, actor_id, {"person.register"})
    except AuthorizationError as exc:
        raise PersonRegistrationError(str(exc)) from exc
    if date_of_birth_precision not in {"exact", "estimated", "unknown"}:
        raise PersonRegistrationError("Précision de date de naissance invalide")
    if date_of_birth_precision == "exact" and not date_of_birth:
        raise PersonRegistrationError("La date de naissance exacte est requise")
    if connection.execute(
        "SELECT 1 FROM facilities WHERE id=? AND active=1", (facility_id,)
    ).fetchone() is None:
        raise PersonRegistrationError("Établissement introuvable ou inactif")

    person_id, file_id = new_id(), new_id()
    now = datetime.now(timezone.utc).isoformat()
    snapshot = {
        "family_name": family_name.strip(), "given_names": given_names.strip(),
        "other_names": other_names.strip(), "date_of_birth": date_of_birth,
        "sex_as_recorded": sex_as_recorded.strip(), "nationality": nationality.strip(),
    }
    after_hash = hashlib.sha256(
        json.dumps(snapshot, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    connection.execute("BEGIN IMMEDIATE")
    try:
        require_permissions(connection, actor_id, {"person.register"})
        connection.execute(
            """INSERT INTO persons
               (id,family_name,given_names,other_names,aliases,date_of_birth,
                date_of_birth_precision,place_of_birth,sex_as_recorded,nationality,
                occupation,usual_residence,origin_commune,created_at,created_by)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (person_id, family_name.strip(), given_names.strip(), other_names.strip(),
             aliases.strip(), date_of_birth, date_of_birth_precision, place_of_birth.strip(),
             sex_as_recorded.strip(), nationality.strip(), occupation.strip(),
             usual_residence.strip(), origin_commune.strip(), now, actor_id),
        )
        connection.execute(
            """INSERT INTO penal_files
               (id,person_id,facility_id,local_file_reference,opened_at,created_by)
               VALUES(?,?,?,?,?,?)""",
            (file_id, person_id, facility_id, file_reference.strip(), opened_at, actor_id),
        )
        previous = connection.execute(
            "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC,rowid DESC LIMIT 1"
        ).fetchone()
        previous_hash = previous["event_hash"] if previous else None
        audit_id = new_id()
        payload = {
            "id": audit_id, "occurred_at_utc": now, "user_id": actor_id,
            "action": "person.register", "entity_type": "person", "entity_id": person_id,
            "reason": reason.strip(), "after_hash": after_hash,
            "previous_event_hash": previous_hash,
        }
        event_hash = hashlib.sha256(
            json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        connection.execute(
            """INSERT INTO audit_events
               (id,occurred_at_utc,user_id,action,entity_type,entity_id,reason,
                after_hash,previous_event_hash,event_hash)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (audit_id, now, actor_id, "person.register", "person", person_id,
             reason.strip(), after_hash, previous_hash, event_hash),
        )
        connection.commit()
        return person_id, file_id
    except Exception:
        connection.rollback()
        raise
