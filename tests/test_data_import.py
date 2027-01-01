from datetime import date

import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.data_import import (
    DataImportError, import_judicial_case_rows, import_person_rows, suggest_mapping, validate_judicial_case_rows, validate_person_rows,
)
from app.services.security import AuthorizationError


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
    judicial_permission_id = db.execute(
        "SELECT id FROM permissions WHERE permission_code='judicial_case.import'"
    ).fetchone()["id"]
    db.execute("INSERT INTO role_permissions(role_id,permission_id) VALUES(?,?)",
               (role_id, judicial_permission_id))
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



def _judicial_case_fixture(db, facility_id, user_id):
    person_id, file_id = new_id(), new_id()
    db.execute(
        "INSERT INTO persons(id,family_name,given_names,created_at,created_by) VALUES(?,?,?,?,?)",
        (person_id, "KASEREKA", "Jean", "2026-01-01", user_id),
    )
    db.execute(
        """INSERT INTO penal_files(id,person_id,facility_id,local_file_reference,opened_at,created_by)
           VALUES(?,?,?,?,?,?)""",
        (file_id, person_id, facility_id, "REG-2020-0042", "2020-03-02", user_id),
    )
    return person_id, file_id


def test_suggest_mapping_understands_judicial_case_headers():
    mapping = suggest_mapping(["N° dossier judiciaire", "Juridiction", "N° écrou",
                               "Qualité procédurale", "Date de rattachement"])
    assert mapping["case_number"] == "N° dossier judiciaire"
    assert mapping["jurisdiction_name"] == "Juridiction"
    assert mapping["local_file_reference"] == "N° écrou"
    assert mapping["procedural_role"] == "Qualité procédurale"
    assert mapping["valid_from"] == "Date de rattachement"


def test_validate_judicial_case_rows_requires_exact_link_fields_and_normalizes_dates():
    rows = validate_judicial_case_rows(
        [{
            "N° dossier judiciaire": " TGI/2020/42 ",
            "Juridiction": "Tribunal de grande instance",
            "N° écrou": "REG-2020-0042",
            "Qualité": "Prévenu",
            "Date de rattachement": "02/03/2020",
        }],
        {
            "case_number": "N° dossier judiciaire",
            "jurisdiction_name": "Juridiction",
            "local_file_reference": "N° écrou",
            "procedural_role": "Qualité",
            "valid_from": "Date de rattachement",
        },
    )
    assert rows[0]["case_number"] == "TGI/2020/42"
    assert rows[0]["valid_from"] == "2020-03-02"
    assert not rows[0]["_errors"]


def test_import_judicial_case_links_only_by_exact_file_reference_and_keeps_source(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        person_id, _file_id = _judicial_case_fixture(db, facility_id, user_id)
        rows = validate_judicial_case_rows(
            [
                {
                    "N° dossier judiciaire": "TGI/2020/42",
                    "Juridiction": "Tribunal de grande instance",
                    "N° écrou": "REG-2020-0042",
                    "Qualité": "Prévenu",
                    "Date de rattachement": "02/03/2020",
                    "Infraction telle que transcrite": "Description source non interprétée",
                    "Note d'archive non mappée": "Mention manuscrite à vérifier",
                },
                {
                    "N° dossier judiciaire": "TGI/2020/42",
                    "Juridiction": "Tribunal de grande instance",
                    "N° écrou": "REG-2020-0042",
                    "Qualité": "Prévenu",
                    "Date de rattachement": "02/03/2020",
                },
            ],
            {
                "case_number": "N° dossier judiciaire",
                "jurisdiction_name": "Juridiction",
                "local_file_reference": "N° écrou",
                "procedural_role": "Qualité",
                "valid_from": "Date de rattachement",
                "offence_description_as_received": "Infraction telle que transcrite",
            },
        )
        result = import_judicial_case_rows(
            db, facility_id=facility_id, actor_id=user_id,
            reason="Migration d'archives fictives", source_name="archives.xlsx", rows=rows,
        )
        assert result["examined"] == 2
        assert result["imported"] == 1
        assert result["duplicates"] == 1
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 1
        case_state = db.execute("SELECT case_state FROM judicial_cases").fetchone()[0]
        assert case_state == "imported_unverified"
        link = db.execute("SELECT person_id, procedural_role FROM person_cases").fetchone()
        assert link["person_id"] == person_id
        assert link["procedural_role"] == "Prévenu"
        batch_row = db.execute(
            "SELECT details FROM import_batch_rows WHERE batch_id=? AND outcome='imported'",
            (result["batch_id"],),
        ).fetchone()
        import json
        details = json.loads(batch_row["details"])
        assert details["matched_person_id"] == person_id
        assert details["source_values"]["offence_description_as_received"] == "Description source non interprétée"
        assert details["raw_source_row"]["Note d'archive non mappée"] == "Mention manuscrite à vérifier"
        assert db.execute("SELECT COUNT(*) FROM detention_titles").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM judicial_decisions").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM committal_records").fetchone()[0] == 0
    finally:
        db.close()


def test_import_judicial_case_rolls_back_when_file_reference_is_unknown(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        rows = validate_judicial_case_rows(
            [{
                "N° dossier judiciaire": "TGI/2020/43",
                "Juridiction": "Tribunal de grande instance",
                "N° écrou": "REFERENCE-ABSENTE",
                "Qualité": "Prévenu",
                "Date de rattachement": "02/03/2020",
            }],
            {
                "case_number": "N° dossier judiciaire",
                "jurisdiction_name": "Juridiction",
                "local_file_reference": "N° écrou",
                "procedural_role": "Qualité",
                "valid_from": "Date de rattachement",
            },
        )
        with pytest.raises(DataImportError, match="référence de dossier inconnue"):
            import_judicial_case_rows(
                db, facility_id=facility_id, actor_id=user_id,
                reason="Test fictif", source_name="archives.xlsx", rows=rows,
            )
        assert db.execute("SELECT COUNT(*) FROM import_batches").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 0
    finally:
        db.close()



def test_one_historical_case_can_be_linked_to_two_exact_person_files(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        first_person, _ = _judicial_case_fixture(db, facility_id, user_id)
        second_person, second_file = new_id(), new_id()
        db.execute(
            "INSERT INTO persons(id,family_name,given_names,created_at,created_by) VALUES(?,?,?,?,?)",
            (second_person, "MUKENDI", "Paul", "2026-01-02", user_id),
        )
        db.execute(
            """INSERT INTO penal_files(id,person_id,facility_id,local_file_reference,opened_at,created_by)
               VALUES(?,?,?,?,?,?)""",
            (second_file, second_person, facility_id, "REG-2020-0043", "2020-03-03", user_id),
        )
        rows = validate_judicial_case_rows(
            [
                {"Affaire": "TGI/2020/99", "Tribunal": "TGI", "N° écrou": "REG-2020-0042",
                 "Qualité": "Prévenu", "Date rattachement": "02/03/2020"},
                {"Affaire": "TGI/2020/99", "Tribunal": "TGI", "N° écrou": "REG-2020-0043",
                 "Qualité": "Prévenu", "Date rattachement": "03/03/2020"},
            ],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "local_file_reference": "N° écrou", "procedural_role": "Qualité",
             "valid_from": "Date rattachement"},
        )
        result = import_judicial_case_rows(
            db, facility_id=facility_id, actor_id=user_id, reason="Test multi-personnes",
            source_name="dossiers.xlsx", rows=rows,
        )
        assert result["imported"] == 2
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 1
        linked = {row["person_id"] for row in db.execute("SELECT person_id FROM person_cases")}
        assert linked == {first_person, second_person}
    finally:
        db.close()



def test_judicial_import_rejects_user_without_permission(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        db.execute(
            """DELETE FROM role_permissions
               WHERE role_id=(SELECT role_id FROM user_roles WHERE user_id=?)
                 AND permission_id=(SELECT id FROM permissions WHERE permission_code='judicial_case.import')""",
            (user_id,),
        )
        rows = validate_judicial_case_rows(
            [{"Affaire": "TGI/2021/01", "Tribunal": "TGI", "N° écrou": "REG-2020-0042",
              "Qualité": "Prévenu", "Date rattachement": "02/03/2020"}],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "local_file_reference": "N° écrou", "procedural_role": "Qualité",
             "valid_from": "Date rattachement"},
        )
        with pytest.raises(AuthorizationError, match="judicial_case.import"):
            import_judicial_case_rows(
                db, facility_id=facility_id, actor_id=user_id,
                reason="Test permission", source_name="archives.csv", rows=rows,
            )
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM import_batches").fetchone()[0] == 0
    finally:
        db.close()


def test_judicial_import_rolls_back_entire_batch_after_later_unknown_reference(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        _judicial_case_fixture(db, facility_id, user_id)
        rows = validate_judicial_case_rows(
            [
                {"Affaire": "TGI/2021/02", "Tribunal": "TGI", "N° écrou": "REG-2020-0042",
                 "Qualité": "Prévenu", "Date rattachement": "02/03/2020"},
                {"Affaire": "TGI/2021/03", "Tribunal": "TGI", "N° écrou": "ABSENT",
                 "Qualité": "Prévenu", "Date rattachement": "03/03/2020"},
            ],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "local_file_reference": "N° écrou", "procedural_role": "Qualité",
             "valid_from": "Date rattachement"},
        )
        with pytest.raises(DataImportError, match="référence de dossier inconnue"):
            import_judicial_case_rows(
                db, facility_id=facility_id, actor_id=user_id,
                reason="Test rollback intégral", source_name="archives.csv", rows=rows,
            )
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM person_cases").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM import_batches").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM import_batch_rows").fetchone()[0] == 0
    finally:
        db.close()


def test_judicial_import_does_not_overwrite_existing_case_metadata(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        person_id, _ = _judicial_case_fixture(db, facility_id, user_id)
        case_id = new_id()
        db.execute(
            """INSERT INTO judicial_cases
               (id,case_number,jurisdiction_name,jurisdiction_level,office_name,
                prosecutor_or_judge_reference,offence_description_as_received,
                case_state,opened_at,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (case_id, "TGI/2020/42", "Tribunal de grande instance", "national",
             "Chambre A", "Référence déjà vérifiée", "Description conservée",
             "open", "2020-01-01", "2020-01-01"),
        )
        rows = validate_judicial_case_rows(
            [{"Affaire": "TGI/2020/42", "Tribunal": "Tribunal de grande instance",
              "Bureau": "Chambre A", "N° écrou": "REG-2020-0042",
              "Qualité": "Prévenu", "Date rattachement": "02/03/2020",
              "Magistrat": "Nouvelle valeur non substituable"}],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "office_name": "Bureau", "local_file_reference": "N° écrou",
             "procedural_role": "Qualité", "valid_from": "Date rattachement",
             "prosecutor_or_judge_reference": "Magistrat"},
        )
        result = import_judicial_case_rows(
            db, facility_id=facility_id, actor_id=user_id,
            reason="Test conservation des données existantes",
            source_name="archives.csv", rows=rows,
        )
        assert result["imported"] == 1
        saved = db.execute(
            "SELECT prosecutor_or_judge_reference, offence_description_as_received, case_state FROM judicial_cases WHERE id=?",
            (case_id,),
        ).fetchone()
        assert saved["prosecutor_or_judge_reference"] == "Référence déjà vérifiée"
        assert saved["offence_description_as_received"] == "Description conservée"
        assert saved["case_state"] == "open"
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 1
        assert db.execute("SELECT person_id FROM person_cases").fetchone()[0] == person_id
    finally:
        db.close()



def test_judicial_import_never_matches_file_reference_from_another_facility(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        other_facility = new_id()
        db.execute(
            "INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)",
            (other_facility, "Autre établissement fictif", "civil", "2026-01-01"),
        )
        person_id, file_id = new_id(), new_id()
        db.execute(
            "INSERT INTO persons(id,family_name,given_names,created_at,created_by) VALUES(?,?,?,?,?)",
            (person_id, "PERSONNE", "Autre établissement", "2026-01-01", user_id),
        )
        db.execute(
            """INSERT INTO penal_files(id,person_id,facility_id,local_file_reference,opened_at,created_by)
               VALUES(?,?,?,?,?,?)""",
            (file_id, person_id, other_facility, "REG-2020-0042", "2020-03-02", user_id),
        )
        rows = validate_judicial_case_rows(
            [{"Affaire": "TGI/2022/01", "Tribunal": "TGI", "N° écrou": "REG-2020-0042",
              "Qualité": "Prévenu", "Date rattachement": "02/03/2020"}],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "local_file_reference": "N° écrou", "procedural_role": "Qualité",
             "valid_from": "Date rattachement"},
        )
        with pytest.raises(DataImportError, match="référence de dossier inconnue"):
            import_judicial_case_rows(
                db, facility_id=facility_id, actor_id=user_id,
                reason="Test d'isolation entre établissements", source_name="archives.csv", rows=rows,
            )
        assert db.execute("SELECT COUNT(*) FROM person_cases").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 0
    finally:
        db.close()


def test_reimporting_same_judicial_link_is_idempotent(tmp_path):
    db, facility_id, user_id = _database(tmp_path)
    try:
        person_id, _ = _judicial_case_fixture(db, facility_id, user_id)
        rows = validate_judicial_case_rows(
            [{"Affaire": "TGI/2022/02", "Tribunal": "TGI", "N° écrou": "REG-2020-0042",
              "Qualité": "Prévenu", "Date rattachement": "02/03/2020"}],
            {"case_number": "Affaire", "jurisdiction_name": "Tribunal",
             "local_file_reference": "N° écrou", "procedural_role": "Qualité",
             "valid_from": "Date rattachement"},
        )
        first = import_judicial_case_rows(
            db, facility_id=facility_id, actor_id=user_id,
            reason="Premier import fictif", source_name="archives.csv", rows=rows,
        )
        second = import_judicial_case_rows(
            db, facility_id=facility_id, actor_id=user_id,
            reason="Deuxième import fictif", source_name="archives.csv", rows=rows,
        )
        assert first["imported"] == 1
        assert second["imported"] == 0
        assert second["duplicates"] == 1
        assert db.execute("SELECT COUNT(*) FROM judicial_cases").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM person_cases WHERE person_id=?", (person_id,)).fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM import_batches").fetchone()[0] == 2
    finally:
        db.close()
