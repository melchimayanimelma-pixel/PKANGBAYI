"""Local account provisioning, authentication and mandatory password renewal."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
ADMIN_PERMISSIONS = (
    ("person.view", "Consulter les personnes détenues"),
    ("person.register", "Créer un dossier individuel"),
    ("person.edit", "Corriger les données d'identité"),
    ("committal.register", "Inscrire au registre d'écrou"),
    ("committal.view", "Consulter le registre d'écrou"),
    ("detention_title.view", "Consulter les titres de détention"),
    ("detention_title.register", "Enregistrer un titre de détention"),
    ("detention_title.verify", "Vérifier un titre de détention"),
    ("document.register", "Enregistrer une pièce documentaire"),
    ("document.view", "Consulter les pièces documentaires"),
    ("document.verify", "Vérifier une pièce documentaire"),
    ("document.medical.register", "Enregistrer une pièce médicale confidentielle"),
    ("document.medical.view", "Consulter une pièce médicale confidentielle"),
    ("document.medical.verify", "Vérifier une pièce médicale confidentielle"),
    ("alerts.view", "Consulter les échéances et alertes"),
    ("audit.view", "Consulter le journal de traçabilité"),
    ("users.manage", "Gérer les comptes du greffe"),
    ("settings.manage", "Gérer les paramètres du greffe"),
)


class AuthenticationError(ValueError):
    """Authentication or account provisioning failed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit_password_event(connection: sqlite3.Connection, user_id: str, action: str, reason: str) -> None:
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    event_id, timestamp = str(uuid4()), _now()
    payload = {"id": event_id, "occurred_at_utc": timestamp, "user_id": user_id,
               "action": action, "entity_type": "user_account", "entity_id": user_id,
               "reason": reason, "previous_event_hash": previous_hash}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id,
            reason, previous_event_hash, event_hash)
           VALUES (?, ?, ?, ?, 'user_account', ?, ?, ?, ?)""",
        (event_id, timestamp, user_id, action, user_id, reason, previous_hash, digest)
    )


def account_count(connection: sqlite3.Connection) -> int:
    return int(connection.execute("SELECT COUNT(*) FROM user_accounts").fetchone()[0])


def create_initial_administrator(connection: sqlite3.Connection, *, username: str,
                                 display_name: str, password: str) -> str:
    """Create the first greffier principal exactly once; no default password."""
    username, display_name = username.strip(), display_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        raise AuthenticationError("Le nom d'utilisateur doit contenir 3 à 32 caractères (lettres, chiffres, . _ -).")
    if not display_name:
        raise AuthenticationError("Le nom complet est obligatoire.")
    if len(password) < 12:
        raise AuthenticationError("Le mot de passe doit contenir au moins 12 caractères.")
    if account_count(connection):
        raise AuthenticationError("Un compte existe déjà. La création initiale est désactivée.")
    user_id, role_id = str(uuid4()), str(uuid4())
    timestamp = _now()
    connection.execute("BEGIN IMMEDIATE")
    try:
        if account_count(connection):
            raise AuthenticationError("Un compte existe déjà. La création initiale est désactivée.")
        connection.execute(
            """INSERT INTO user_accounts
               (id, username, password_hash, display_name, active, must_change_password, created_at)
               VALUES (?, ?, ?, ?, 1, 0, ?)""",
            (user_id, username, _HASHER.hash(password), display_name, timestamp),
        )
        connection.execute(
            "INSERT INTO roles(id, role_code, role_name) VALUES (?, 'greffier_principal', 'Greffier principal')",
            (role_id,),
        )
        for code, description in ADMIN_PERMISSIONS:
            connection.execute(
                "INSERT OR IGNORE INTO permissions(id, permission_code, description) VALUES (?, ?, ?)",
                (str(uuid4()), code, description),
            )
            permission = connection.execute(
                "SELECT id FROM permissions WHERE permission_code = ?", (code,)
            ).fetchone()
            connection.execute(
                "INSERT OR IGNORE INTO role_permissions(role_id, permission_id) VALUES (?, ?)",
                (role_id, permission["id"]),
            )
        connection.execute("INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)", (user_id, role_id))
        from app.services.account_management import ensure_default_roles
        ensure_default_roles(connection)
        connection.commit()
        return user_id
    except Exception:
        connection.rollback()
        raise


def authenticate(connection: sqlite3.Connection, *, username: str, password: str) -> dict:
    row = connection.execute(
        """SELECT id, username, password_hash, display_name, active, must_change_password
           FROM user_accounts WHERE username = ? COLLATE NOCASE""", (username.strip(),)
    ).fetchone()
    if row is None or row["active"] != 1:
        raise AuthenticationError("Identifiants incorrects ou compte désactivé.")
    try:
        valid = _HASHER.verify(row["password_hash"], password)
    except (VerifyMismatchError, InvalidHashError, TypeError):
        valid = False
    if not valid:
        raise AuthenticationError("Identifiants incorrects ou compte désactivé.")
    if _HASHER.check_needs_rehash(row["password_hash"]):
        connection.execute("UPDATE user_accounts SET password_hash=? WHERE id=?", (_HASHER.hash(password), row["id"]))
    timestamp, session_id = _now(), str(uuid4())
    connection.execute("UPDATE user_accounts SET last_login_at=? WHERE id=?", (timestamp, row["id"]))
    event_id = str(uuid4())
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    payload = {"id": event_id, "occurred_at_utc": timestamp, "user_id": row["id"],
               "action": "auth.login", "entity_type": "user_account", "entity_id": row["id"],
               "reason": "Connexion locale réussie", "session_id": session_id,
               "previous_event_hash": previous_hash}
    event_hash = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id, reason,
            session_id, previous_event_hash, event_hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (event_id, timestamp, row["id"], "auth.login", "user_account", row["id"],
         "Connexion locale réussie", session_id, previous_hash, event_hash),
    )
    return {"id": row["id"], "username": row["username"], "display_name": row["display_name"],
            "must_change_password": bool(row["must_change_password"]), "session_id": session_id}


def change_password(connection: sqlite3.Connection, *, user_id: str,
                    current_password: str, new_password: str) -> None:
    """Change a local password and clear the mandatory first-login flag atomically."""
    if len(new_password) < 12:
        raise AuthenticationError("Le nouveau mot de passe doit contenir au moins 12 caractères.")
    if current_password == new_password:
        raise AuthenticationError("Choisissez un mot de passe différent du mot de passe initial.")
    connection.execute("BEGIN IMMEDIATE")
    try:
        row = connection.execute(
            "SELECT password_hash, active FROM user_accounts WHERE id=?", (user_id,)
        ).fetchone()
        if row is None or row["active"] != 1:
            raise AuthenticationError("Compte introuvable ou désactivé.")
        try:
            valid = _HASHER.verify(row["password_hash"], current_password)
        except (VerifyMismatchError, InvalidHashError, TypeError):
            valid = False
        if not valid:
            raise AuthenticationError("Le mot de passe actuel est incorrect.")
        connection.execute(
            "UPDATE user_accounts SET password_hash=?, must_change_password=0 WHERE id=?",
            (_HASHER.hash(new_password), user_id)
        )
        _audit_password_event(connection, user_id, "auth.password_change", "Changement obligatoire du mot de passe")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
