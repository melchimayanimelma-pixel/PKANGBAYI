from datetime import date

import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.data_import import (
    DataImportError, import_person_rows, suggest_mapping, validate_person_rows,
)


def _database(tmp_path):
    path = tmp_path / "import.sqlite3"
    initialize_database(path)
    db = open_database(path)
    facility_id, user_id, role_id = new_id(), new_id(), new_id()
    db.execute("INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)",
               (facility_id, "Établissement fictif", "civil", "2026-01-01"))
    db.execute("INSERT INTO user_accounts(id,username,password_hash,display_name,created_at) VALUES(?,?,?,?,?)",
               (user_id, "importer", "test-hash", "Agent fictif", "2026-01-01"))
    db.execute("INSERT INTO roles(id,role_code,role_name) VALUES(?,?,?)",
               (role_id, "test", "Test"))
    permission_id = new_id()
    db.execute("INSERT INTO permissions(id,permission_code,description) VALUES(?,?,?)",
               (permission_id, "person.register", "Import fictif"))
    db.execute("INSERT INTO user_roles(user_id,role_id) VALUES(?,?)", (user_id, role_id))
    db.execute("INSERT INTO role_permissions(role_id,permission_id) VALUES(?,?)",
               (role_id, permission_id))
    return db, facility_id, user_id


def test_suggest_mapping_understands_french_headers():
    mapping = suggest_mapping(["Nom", "Prénom(s)", "Date de naissance", "N° écrou"])
    assert mapping["family_name"] == "Nom"
    assert mapping["given_names"] == "Prénom(s)"
    assert mapping["date_of_birth"] == "Date de naissance"


def test_validate_rows_reports_missing_name_and_normalizes_date():
    rows = validate_person_rows(
        [{"Nom": "  KABILA ", "Naissance": "31/12/2000"},
         {"Nom": "", "Naissance": "date invalide"}],
        {"family_name": "Nom", "date_of_birth": "Naissance"},
    )
    assert rows[0]["family_name"] == "KABILA"
    assert rows[0]["date_of_birth"] == "2000-12-31"
    assert rows[1]["_errors"]


def test_import_people_is_atomic_and_skips_exact_duplicates(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        rows = validate_person_rows(
            [{"Nom": "KABILA", "Prénom": "Jean", "Naissance": date(2000, 1, 2), "Ouverture": "01/01/2026"},
             {"Nom": "KABILA", "Prénom": "Jean", "Naissance": date(2000, 1, 2), "Ouverture": "01/01/2026"}],
            {"family_name": "Nom", "given_names": "Prénom", "date_of_birth": "Naissance", "opened_at": "Ouverture"},
        )
        result = import_person_rows(db, facility_id=facility_id, actor_id=user_id,
                                    reason="Migration historique fictive", source_name="test.xlsx",
                                    rows=rows)
        assert result["examined"] == 2
        assert result["imported"] == 1
        assert result["duplicates"] == 1
        assert db.execute("SELECT COUNT(*) FROM persons").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM import_batches").fetchone()[0] == 1
    finally:
        db.close()


def test_import_requires_permission_and_valid_rows(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        with pytest.raises(DataImportError):
            import_person_rows(db, facility_id=facility_id, actor_id=user_id,
                               reason="", source_name="test.csv", rows=[])
        with pytest.raises(DataImportError):
            import_person_rows(db, facility_id=facility_id, actor_id=user_id,
                               reason="Test", source_name="test.csv",
                               rows=[{"family_name": "", "_source_row": 2, "_errors": ["Nom manquant"]}])
    finally:
        db.close()


def test_import_preserves_aliases_and_origin_commune(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        rows = validate_person_rows(
            [{"Nom": "MUKENDI", "Alias": "KASONGO", "Commune d'origine": "Goma",
              "Ouverture": "02/01/2026"}],
            {"family_name": "Nom", "aliases": "Alias",
             "origin_commune": "Commune d'origine", "opened_at": "Ouverture"},
        )
        result = import_person_rows(
            db, facility_id=facility_id, actor_id=user_id,
            reason="Migration historique fictive", source_name="test.xlsx", rows=rows
        )
        person = db.execute(
            "SELECT aliases, origin_commune FROM persons WHERE id=?",
            (result["imported_person_ids"][0],)
        ).fetchone()
        assert person["aliases"] == "KASONGO"
        assert person["origin_commune"] == "Goma"
    finally:
        db.close()


def test_suggest_mapping_includes_aliases_and_origin_commune():
    mapping = suggest_mapping(["Surnoms", "Commune d'origine"])
    assert mapping["aliases"] == "Surnoms"
    assert mapping["origin_commune"] == "Commune d'origine"


def test_validate_rows_normalizes_aliases_and_origin_commune():
    rows = validate_person_rows(
        [{"Nom": "KABILA", "Alias": "  KASONGO  ", "Commune d'origine": " Goma " , "Ouverture": "01/01/2026"}],
        {"family_name": "Nom", "aliases": "Alias", "origin_commune": "Commune d'origine", "opened_at": "Ouverture"},
    )
    assert rows[0]["aliases"] == "KASONGO"
    assert rows[0]["origin_commune"] == "Goma"
