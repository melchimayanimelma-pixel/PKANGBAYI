import pytest

from app.database import initialize_database, open_database
from app.services.authentication import create_initial_administrator
from app.services.account_management import (
    AccountManagementError, create_account, list_accounts, set_account_active
)
from app.services.security import AuthorizationError, user_permissions


PASSWORD = "MotDePasse-Securise-2026!"


def prepared_database(tmp_path):
    path = tmp_path / "accounts.sqlite3"
    initialize_database(path)
    db = open_database(path)
    admin_id = create_initial_administrator(
        db, username="admin", display_name="Administrateur", password=PASSWORD
    )
    return db, admin_id


def test_admin_can_create_greffier_and_permissions_are_limited(tmp_path):
    db, admin_id = prepared_database(tmp_path)
    try:
        user_id = create_account(
            db, actor_id=admin_id, username="greffier.one",
            display_name="Greffier Un", password=PASSWORD, role_code="greffier"
        )
        permissions = user_permissions(db, user_id)
        assert "person.register" in permissions
        assert "committal.register" in permissions
        assert "users.manage" not in permissions
        accounts = list_accounts(db, admin_id)
        assert any(row["id"] == user_id and row["active"] == 1 for row in accounts)
        assert db.execute(
            "SELECT action FROM audit_events WHERE entity_id=? ORDER BY occurred_at_utc DESC LIMIT 1",
            (user_id,)
        ).fetchone()[0] == "user.create"
    finally:
        db.close()


def test_non_manager_cannot_list_or_create_accounts(tmp_path):
    db, admin_id = prepared_database(tmp_path)
    try:
        clerk_id = create_account(
            db, actor_id=admin_id, username="greffier.two",
            display_name="Greffier Deux", password=PASSWORD, role_code="greffier"
        )
        with pytest.raises(AuthorizationError):
            list_accounts(db, clerk_id)
        with pytest.raises(AuthorizationError):
            create_account(
                db, actor_id=clerk_id, username="intrus",
                display_name="Intrus", password=PASSWORD, role_code="surveillant"
            )
    finally:
        db.close()


def test_cannot_disable_self_or_last_active_administrator(tmp_path):
    db, admin_id = prepared_database(tmp_path)
    try:
        with pytest.raises(AccountManagementError, match="propre compte"):
            set_account_active(db, actor_id=admin_id, target_user_id=admin_id, active=False)
    finally:
        db.close()


def test_admin_can_disable_and_reactivate_other_account(tmp_path):
    db, admin_id = prepared_database(tmp_path)
    try:
        clerk_id = create_account(
            db, actor_id=admin_id, username="greffier.three",
            display_name="Greffier Trois", password=PASSWORD, role_code="greffier"
        )
        set_account_active(db, actor_id=admin_id, target_user_id=clerk_id, active=False)
        assert db.execute("SELECT active FROM user_accounts WHERE id=?", (clerk_id,)).fetchone()[0] == 0
        set_account_active(db, actor_id=admin_id, target_user_id=clerk_id, active=True)
        assert db.execute("SELECT active FROM user_accounts WHERE id=?", (clerk_id,)).fetchone()[0] == 1
    finally:
        db.close()
