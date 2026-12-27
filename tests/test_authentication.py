import pytest

from app.database import initialize_database, open_database
from app.services.authentication import (
    AuthenticationError, account_count, authenticate, create_initial_administrator
)


def test_first_admin_is_created_once_with_argon2_hash(tmp_path):
    path = tmp_path / "auth.sqlite3"
    initialize_database(path)
    db = open_database(path)
    try:
        user_id = create_initial_administrator(
            db, username="greffier.admin", display_name="Administrateur de test",
            password="MotDePasse-Securise-2026!"
        )
        assert account_count(db) == 1
        stored = db.execute(
            "SELECT password_hash FROM user_accounts WHERE id = ?", (user_id,)
        ).fetchone()["password_hash"]
        assert stored.startswith("$argon2")
        assert stored != "MotDePasse-Securise-2026!"
        assert db.execute(
            "SELECT COUNT(*) FROM user_roles WHERE user_id = ?", (user_id,)
        ).fetchone()[0] == 1
        with pytest.raises(AuthenticationError, match="existe déjà"):
            create_initial_administrator(
                db, username="second.admin", display_name="Second",
                password="MotDePasse-Securise-2026!"
            )
    finally:
        db.close()


def test_authentication_success_records_session_and_audit(tmp_path):
    path = tmp_path / "auth.sqlite3"
    initialize_database(path)
    db = open_database(path)
    try:
        create_initial_administrator(
            db, username="admin", display_name="Administrateur",
            password="MotDePasse-Securise-2026!"
        )
        user = authenticate(db, username="ADMIN", password="MotDePasse-Securise-2026!")
        assert user["username"] == "admin"
        assert user["display_name"] == "Administrateur"
        assert user["session_id"]
        assert db.execute(
            "SELECT action FROM audit_events WHERE user_id = ?", (user["id"],)
        ).fetchone()[0] == "auth.login"
        assert db.execute(
            "SELECT last_login_at FROM user_accounts WHERE id = ?", (user["id"],)
        ).fetchone()[0]
    finally:
        db.close()


def test_wrong_password_and_inactive_account_are_rejected(tmp_path):
    path = tmp_path / "auth.sqlite3"
    initialize_database(path)
    db = open_database(path)
    try:
        user_id = create_initial_administrator(
            db, username="admin", display_name="Administrateur",
            password="MotDePasse-Securise-2026!"
        )
        with pytest.raises(AuthenticationError, match="Identifiants incorrects"):
            authenticate(db, username="admin", password="incorrect")
        db.execute("UPDATE user_accounts SET active = 0 WHERE id = ?", (user_id,))
        with pytest.raises(AuthenticationError, match="Identifiants incorrects"):
            authenticate(db, username="admin", password="MotDePasse-Securise-2026!")
    finally:
        db.close()


def test_password_policy_is_enforced(tmp_path):
    path = tmp_path / "auth.sqlite3"
    initialize_database(path)
    db = open_database(path)
    try:
        with pytest.raises(AuthenticationError, match="12 caractères"):
            create_initial_administrator(
                db, username="admin", display_name="Administrateur", password="court"
            )
    finally:
        db.close()
