"""Database-backed authorization helpers. UI-supplied permissions are never trusted."""
from __future__ import annotations

import sqlite3
import unicodedata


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


_MEDICAL_CATEGORY_MARKERS = ("medical", "sante", "sanitaire", "clinique", "hospital", "ordonnance", "diagnostic", "examen medical", "consultation medicale")


def is_medical_document_category(category: str) -> bool:
    """Classify sensitive health-related document categories, accent-insensitively."""
    value = unicodedata.normalize("NFKD", str(category or "").casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = " ".join(value.replace("_", " ").replace("-", " ").split())
    return any(marker in value for marker in _MEDICAL_CATEGORY_MARKERS)


def require_document_category_permission(connection: sqlite3.Connection, user_id: str, category: str, action: str, medical_confidential: bool = False) -> None:
    """Require ordinary document permission and an extra grant for medical records."""
    require_permissions(connection, user_id, {f"document.{action}"})
    if medical_confidential or is_medical_document_category(category):
        require_permissions(connection, user_id, {f"document.medical.{action}"})
