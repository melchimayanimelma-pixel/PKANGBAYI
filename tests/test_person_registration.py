import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.person_registration import register_person_and_file, PersonRegistrationError


def setup_db(tmp_path):
    path = tmp_path / "test.sqlite3"
    initialize_database(path)
    db = open_database(path)
    facility_id, user_id, role_id, permission_id = new_id(), new_id(), new_id(), new_id()
    db.execute("INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)",
               (facility_id, "Établissement test", "prison centrale", "2026-12-26"))
    db.execute("INSERT INTO user_accounts(id,username,password_hash,display_name,created_at) VALUES(?,?,?,?,?)",
               (user_id, "test.greffe", "test-hash", "Greffier fictif", "2026-12-26"))
    db.execute("INSERT INTO roles(id,role_code,role_name) VALUES(?,?,?)",
               (role_id, "test", "Test"))
    db.execute("INSERT INTO permissions(id,permission_code,description) VALUES(?,?,?)",
               (permission_id, "person.register", "Créer un dossier individuel"))
    db.execute("INSERT INTO user_roles(user_id,role_id) VALUES(?,?)", (user_id, role_id))
    db.execute("INSERT INTO role_permissions(role_id,permission_id) VALUES(?,?)", (role_id, permission_id))
    return db, facility_id, user_id


def test_register_person_and_penal_file_without_admission(tmp_path):
    db, fid, actor = setup_db(tmp_path)
    pid, pf = register_person_and_file(
        db, facility_id=fid, family_name="MUKENDI", given_names="Jean",
        file_reference="DP-001", opened_at="2026-12-26",
        reason="Ouverture initiale", actor_id=actor
    )
    assert db.execute("SELECT family_name FROM persons WHERE id=?", (pid,)).fetchone()[0] == "MUKENDI"
    assert db.execute("SELECT person_id FROM penal_files WHERE id=?", (pf,)).fetchone()[0] == pid
    assert db.execute("SELECT COUNT(*) FROM committal_records").fetchone()[0] == 0
    assert db.execute("SELECT user_id FROM audit_events WHERE entity_id=?", (pid,)).fetchone()[0] == actor
    db.close()


def test_rejects_missing_name_and_rolls_back(tmp_path):
    db, fid, actor = setup_db(tmp_path)
    with pytest.raises(PersonRegistrationError):
        register_person_and_file(db, facility_id=fid, family_name=" ",
                                 file_reference="DP-1", opened_at="2026-12-26",
                                 reason="test", actor_id=actor)
    assert db.execute("SELECT COUNT(*) FROM persons").fetchone()[0] == 0
    db.close()


def test_duplicate_file_reference_rolls_back_person(tmp_path):
    db, fid, actor = setup_db(tmp_path)
    args = dict(facility_id=fid, family_name="KABUYA", file_reference="DP-1",
                opened_at="2026-12-26", reason="test", actor_id=actor)
    register_person_and_file(db, **args)
    with pytest.raises(Exception):
        register_person_and_file(db, **args)
    assert db.execute("SELECT COUNT(*) FROM persons").fetchone()[0] == 1
    db.close()


def test_registration_requires_authenticated_actor(tmp_path):
    db, fid, _actor = setup_db(tmp_path)
    with pytest.raises(PersonRegistrationError):
        register_person_and_file(db, facility_id=fid, family_name="TEST",
                                 file_reference="DP-2", opened_at="2026-12-26",
                                 reason="test")
    db.close()
