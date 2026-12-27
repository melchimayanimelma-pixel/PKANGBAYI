"""Local account provisioning and password authentication for PKANGBAYI."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.services.security import AuthorizationError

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
    ("document.verify", "Vérifier une pièce documentaire"),
    ("alerts.view", "Consulter les échéances et alertes"),
    ("audit.view", "Consulter le journal de traçabilité"),
    ("users.manage", "Gérer les comptes utilisateurs"),
    ("settings.manage", "Gérer les paramètres"),
)


class AuthenticationError(ValueError):
    """Authentication or account provisioning failed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def account_count(connection: sqlite3.Connection) -> int:
    return int(connection.execute("SELECT COUNT(*) FROM user_accounts").fetchone()[0])


def create_initial_administrator(connection: sqlite3.Connection, *, username: str,
                                 display_name: str, password: str) -> str:
    """Create the first local administrator exactly once; never sets a default password."""
    username = username.strip()
    display_name = display_name.strip()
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
    password_hash = _HASHER.hash(password)
    connection.execute("BEGIN IMMEDIATE")
    try:
        if account_count(connection):
            raise AuthenticationError("Un compte existe déjà. La création initiale est désactivée.")
        connection.execute(
            """INSERT INTO user_accounts
               (id, username, password_hash, display_name, active, must_change_password, created_at)
               VALUES (?, ?, ?, ?, 1, 0, ?)""",
            (user_id, username, password_hash, display_name, timestamp),
        )
        connection.execute(
            "INSERT INTO roles(id, role_code, role_name) VALUES (?, 'administrateur', 'Administrateur')",
            (role_id,),
        )
        for code, description in ADMIN_PERMISSIONS:
            permission_id = str(uuid4())
            connection.execute(
                "INSERT INTO permissions(id, permission_code, description) VALUES (?, ?, ?)",
                (permission_id, code, description),
            )
            connection.execute(
                "INSERT INTO role_permissions(role_id, permission_id) VALUES (?, ?)",
                (role_id, permission_id),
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
           FROM user_accounts WHERE username = ? COLLATE NOCASE""",
        (username.strip(),),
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
        connection.execute("UPDATE user_accounts SET password_hash = ? WHERE id = ?",
                           (_HASHER.hash(password), row["id"]))
    timestamp, session_id = _now(), str(uuid4())
    connection.execute("UPDATE user_accounts SET last_login_at = ? WHERE id = ?", (timestamp, row["id"]))
    event_id = str(uuid4())
    payload = {"id": event_id, "occurred_at_utc": timestamp, "user_id": row["id"],
               "action": "auth.login", "entity_type": "user_account", "entity_id": row["id"],
               "reason": "Connexion locale réussie", "session_id": session_id}
    event_hash = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id, reason, session_id, event_hash)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (event_id, timestamp, row["id"], "auth.login", "user_account", row["id"],
         "Connexion locale réussie", session_id, event_hash),
    )
    return {"id": row["id"], "username": row["username"], "display_name": row["display_name"],
            "must_change_password": bool(row["must_change_password"]), "session_id": session_id}
