"""Local account administration with server-side permission checks."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from argon2 import PasswordHasher
from app.services.security import AuthorizationError, require_permissions

_HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
ROLE_DEFINITIONS = {
    "greffier": ("Greffier", {
        "person.view", "person.register", "person.edit", "committal.register",
        "committal.view", "detention_title.view", "detention_title.register",
        "document.register", "alerts.view", "audit.view"
    }),
    "directeur": ("Directeur", {
        "person.view", "person.register", "person.edit", "committal.register",
        "committal.view", "detention_title.view", "detention_title.register",
        "detention_title.verify", "document.register", "document.verify",
        "alerts.view", "audit.view", "users.manage"
    }),
    "surveillant": ("Surveillant", {"person.view", "committal.view"}),
    "administrateur": ("Administrateur", {
        "person.view", "person.register", "person.edit", "committal.register",
        "committal.view", "detention_title.view", "detention_title.register",
        "detention_title.verify", "document.register", "document.verify",
        "alerts.view", "audit.view", "users.manage", "settings.manage"
    }),
}


class AccountManagementError(ValueError):
    pass


def _audit(connection: sqlite3.Connection, actor_id: str, action: str,
           entity_id: str, reason: str) -> None:
    previous = connection.execute(
        "SELECT event_hash FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 1"
    ).fetchone()
    previous_hash = previous["event_hash"] if previous else None
    event_id = str(uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()
    payload = {
        "id": event_id, "occurred_at_utc": timestamp, "user_id": actor_id,
        "action": action, "entity_type": "user_account", "entity_id": entity_id,
        "reason": reason, "previous_event_hash": previous_hash
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    connection.execute(
        """INSERT INTO audit_events
           (id, occurred_at_utc, user_id, action, entity_type, entity_id,
            reason, previous_event_hash, event_hash)
           VALUES (?, ?, ?, ?, 'user_account', ?, ?, ?, ?)""",
        (event_id, timestamp, actor_id, action, entity_id, reason, previous_hash, digest)
    )


def ensure_default_roles(connection: sqlite3.Connection) -> None:
    """Create the reviewed least-privilege role presets without overwriting custom grants."""
    permission_codes = sorted({code for _, grants in ROLE_DEFINITIONS.values() for code in grants})
    for code in permission_codes:
        connection.execute(
            "INSERT OR IGNORE INTO permissions(id, permission_code, description) VALUES (?, ?, ?)",
            (str(uuid4()), code, code.replace(".", " — ").replace("_", " ").capitalize())
        )
    for role_code, (role_name, grants) in ROLE_DEFINITIONS.items():
        connection.execute(
            "INSERT OR IGNORE INTO roles(id, role_code, role_name) VALUES (?, ?, ?)",
            (str(uuid4()), role_code, role_name)
        )
        role = connection.execute("SELECT id FROM roles WHERE role_code=?", (role_code,)).fetchone()
        for permission_code in grants:
            permission = connection.execute(
                "SELECT id FROM permissions WHERE permission_code=?", (permission_code,)
            ).fetchone()
            connection.execute(
                "INSERT OR IGNORE INTO role_permissions(role_id, permission_id) VALUES (?, ?)",
                (role["id"], permission["id"])
            )


def list_accounts(connection: sqlite3.Connection, actor_id: str) -> list[dict]:
    require_permissions(connection, actor_id, {"users.manage"})
    rows = connection.execute(
        """SELECT u.id, u.username, u.display_name, u.active, u.created_at,
                  u.last_login_at, COALESCE(GROUP_CONCAT(r.role_name, ', '), 'Sans rôle') AS roles
           FROM user_accounts u
           LEFT JOIN user_roles ur ON ur.user_id=u.id
           LEFT JOIN roles r ON r.id=ur.role_id
           GROUP BY u.id ORDER BY u.display_name COLLATE NOCASE"""
    ).fetchall()
    return [dict(row) for row in rows]


def create_account(connection: sqlite3.Connection, *, actor_id: str,
                   username: str, display_name: str, password: str,
                   role_code: str) -> str:
    require_permissions(connection, actor_id, {"users.manage"})
    username, display_name = username.strip(), display_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
        raise AccountManagementError("L'identifiant doit contenir 3 à 32 caractères : lettres, chiffres, . _ -.")
    if not display_name:
        raise AccountManagementError("Le nom complet est obligatoire.")
    if len(password) < 12:
        raise AccountManagementError("Le mot de passe doit contenir au moins 12 caractères.")
    if role_code not in ROLE_DEFINITIONS:
        raise AccountManagementError("Le rôle sélectionné n'est pas autorisé.")
    role = connection.execute("SELECT id FROM roles WHERE role_code=?", (role_code,)).fetchone()
    if role is None:
        raise AccountManagementError("Les rôles par défaut ne sont pas initialisés.")
    user_id = str(uuid4())
    connection.execute("BEGIN IMMEDIATE")
    try:
        require_permissions(connection, actor_id, {"users.manage"})
        connection.execute(
            """INSERT INTO user_accounts
               (id, username, password_hash, display_name, active, must_change_password, created_at)
               VALUES (?, ?, ?, ?, 1, 1, ?)""",
            (user_id, username, _HASHER.hash(password), display_name,
             datetime.now(timezone.utc).isoformat())
        )
        connection.execute("INSERT INTO user_roles(user_id, role_id) VALUES (?, ?)",
                           (user_id, role["id"]))
        _audit(connection, actor_id, "user.create", user_id, "Création d'un compte local")
        connection.commit()
        return user_id
    except Exception:
        connection.rollback()
        raise


def set_account_active(connection: sqlite3.Connection, *, actor_id: str,
                       target_user_id: str, active: bool) -> None:
    require_permissions(connection, actor_id, {"users.manage"})
    if actor_id == target_user_id and not active:
        raise AccountManagementError("Vous ne pouvez pas désactiver votre propre compte.")
    connection.execute("BEGIN IMMEDIATE")
    try:
        require_permissions(connection, actor_id, {"users.manage"})
        target = connection.execute(
            "SELECT id, active FROM user_accounts WHERE id=?", (target_user_id,)
        ).fetchone()
        if target is None:
            raise AccountManagementError("Compte introuvable.")
        if not active:
            is_admin = connection.execute(
                """SELECT 1 FROM user_roles ur JOIN roles r ON r.id=ur.role_id
                   WHERE ur.user_id=? AND r.role_code='administrateur'""",
                (target_user_id,)
            ).fetchone()
            if is_admin:
                remaining = connection.execute(
                    """SELECT COUNT(*) FROM user_accounts u
                       JOIN user_roles ur ON ur.user_id=u.id
                       JOIN roles r ON r.id=ur.role_id
                       WHERE u.active=1 AND u.id<>? AND r.role_code='administrateur'""",
                    (target_user_id,)
                ).fetchone()[0]
                if remaining < 1:
                    raise AccountManagementError("Impossible de désactiver le dernier administrateur actif.")
        connection.execute("UPDATE user_accounts SET active=? WHERE id=?",
                           (1 if active else 0, target_user_id))
        _audit(connection, actor_id, "user.activate" if active else "user.deactivate",
               target_user_id, "Modification de l'état du compte")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
