"""Database-backed authorization helpers. UI-supplied permissions are never trusted."""
from __future__ import annotations

import sqlite3


class AuthorizationError(PermissionError):
    """Raised when an active account lacks a required permission."""


def user_permissions(connection: sqlite3.Connection, user_id: str) -> set[str]:
    user = connection.execute(
        "SELECT active FROM user_accounts WHERE id = ?", (user_id,)
    ).fetchone()
    if user is None or user["active"] != 1:
        raise AuthorizationError("The acting user does not exist or is inactive")
    rows = connection.execute(
        """SELECT DISTINCT p.permission_code
           FROM user_roles ur
           JOIN role_permissions rp ON rp.role_id = ur.role_id
           JOIN permissions p ON p.id = rp.permission_id
           WHERE ur.user_id = ?""",
        (user_id,),
    ).fetchall()
    return {row["permission_code"] for row in rows}


def require_permissions(connection: sqlite3.Connection, user_id: str,
                        required: set[str]) -> None:
    missing = required - user_permissions(connection, user_id)
    if missing:
        raise AuthorizationError("Missing permissions: " + ", ".join(sorted(missing)))
