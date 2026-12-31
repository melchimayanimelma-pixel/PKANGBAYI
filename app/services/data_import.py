"""Offline, preview-first import adapters for Excel, CSV and Microsoft Access.

Source files are opened read-only. Access requires the Microsoft Access ODBC driver.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from app.services.security import require_permissions

MAX_SOURCE_BYTES = 250 * 1024 * 1024
MAX_ROWS = 250_000
PERSON_FIELDS = {
    "family_name", "given_names", "other_names", "aliases", "date_of_birth",
    "place_of_birth", "sex_as_recorded", "nationality", "occupation",
    "usual_residence", "origin_commune", "file_reference", "opened_at",
}


class DataImportError(ValueError):
    """Raised when a source file or import mapping is invalid."""


def _date_value(value: Any, field: str) -> str | None:
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError as exc:
        raise DataImportError(f"Date invalide dans {field}: {raw}") from exc


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(ch for ch in value if not unicodedata.combining(ch))
                    .replace("_", " ").split())


def list_access_tables(path: str | Path) -> list[str]:
    source = Path(path)
    if source.suffix.lower() not in {".mdb", ".accdb"} or not source.is_file() or source.is_symlink():
        raise DataImportError("Sélectionnez une base Access .mdb ou .accdb valide.")
    try:
        import pyodbc
    except ImportError as exc:
        raise DataImportError("Le connecteur Access ODBC n'est pas installé.") from exc
    drivers = [d for d in pyodbc.drivers() if "Microsoft Access Driver" in d]
    if not drivers:
        raise DataImportError(
            "Le pilote Microsoft Access ODBC (ACE) est absent. Installez le moteur "
            "Microsoft Access Database Engine compatible avec l'architecture de PKANGBAYI."
        )
    connection = pyodbc.connect(
        f"DRIVER={{{drivers[0]}}};DBQ={source};READONLY=1;",
        readonly=True, autocommit=True, timeout=10
    )
    try:
        return sorted({row.table_name for row in connection.cursor().tables()
                       if row.table_type == "TABLE"})
    finally:
        connection.close()


def list_excel_sheets(path: str | Path) -> list[str]:
    source = Path(path)
    if source.suffix.lower() == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise DataImportError("Le lecteur Excel .xlsx n'est pas installé.") from exc
        workbook = load_workbook(source, read_only=True, data_only=True)
        try:
            return list(workbook.sheetnames)
        finally:
            workbook.close()
    if source.suffix.lower() == ".xls":
        try:
            import xlrd
        except ImportError as exc:
            raise DataImportError("Le lecteur Excel .xls n'est pas installé.") from exc
        workbook = xlrd.open_workbook(str(source), on_demand=True)
        try:
            return workbook.sheet_names()
        finally:
            workbook.release_resources()
    return []


def read_source(path: str | Path, *, sheet_name: str | None = None,
                table_name: str | None = None, limit: int = MAX_ROWS) -> tuple[list[str], list[dict[str, Any]]]:
    """Read a source into memory for preview. Never opens a source for writing."""
    source = Path(path)
    if not source.is_file() or source.is_symlink():
        raise DataImportError("Le fichier source est introuvable ou non sûr.")
    if source.stat().st_size > MAX_SOURCE_BYTES:
        raise DataImportError("Le fichier dépasse la taille maximale de 250 Mo.")
    suffix = source.suffix.lower()
    if suffix == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            sample = stream.read(8192)
            stream.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            except csv.Error:
                dialect = csv.excel
            reader = csv.DictReader(stream, dialect=dialect)
            if not reader.fieldnames:
                raise DataImportError("Le fichier CSV ne contient pas d'en-têtes.")
            rows = []
            for index, row in enumerate(reader):
                if index >= limit:
                    raise DataImportError(f"Le fichier dépasse la limite de {limit} lignes.")
                rows.append(dict(row))
            return [str(x) for x in reader.fieldnames], rows
    if suffix == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise DataImportError("Le lecteur Excel .xlsx n'est pas installé.") from exc
        workbook = load_workbook(source, read_only=True, data_only=True)
        try:
            names = workbook.sheetnames
            selected = sheet_name or (names[0] if names else None)
            if selected not in names:
                raise DataImportError("La feuille Excel sélectionnée n'existe pas.")
            iterator = workbook[selected].iter_rows(values_only=True)
            try:
                header_row = next(iterator)
            except StopIteration:
                raise DataImportError("La feuille Excel est vide.")
            headers = [str(value).strip() if value is not None else "" for value in header_row]
            if not any(headers):
                raise DataImportError("La première ligne doit contenir les en-têtes.")
            rows = []
            for index, values in enumerate(iterator):
                if index >= limit:
                    raise DataImportError(f"La feuille dépasse la limite de {limit} lignes.")
                rows.append({headers[i]: values[i] if i < len(values) else None
                             for i in range(len(headers)) if headers[i]})
            return [h for h in headers if h], rows
        finally:
            workbook.close()
    if suffix == ".xls":
        try:
            import xlrd
        except ImportError as exc:
            raise DataImportError("Le lecteur Excel .xls n'est pas installé.") from exc
        workbook = xlrd.open_workbook(str(source), on_demand=True)
        try:
            names = workbook.sheet_names()
            selected = sheet_name or (names[0] if names else None)
            if selected not in names:
                raise DataImportError("La feuille Excel sélectionnée n'existe pas.")
            sheet = workbook.sheet_by_name(selected)
            headers = [str(sheet.cell_value(0, col)).strip() for col in range(sheet.ncols)]
            rows = []
            for row_index in range(1, sheet.nrows):
                if len(rows) >= limit:
                    raise DataImportError(f"La feuille dépasse la limite de {limit} lignes.")
                record = {}
                for col, header in enumerate(headers):
                    if not header:
                        continue
                    value = sheet.cell_value(row_index, col)
                    if sheet.cell_type(row_index, col) == xlrd.XL_CELL_DATE:
                        value = xlrd.xldate.xldate_as_datetime(value, workbook.datemode)
                    record[header] = value
                rows.append(record)
            return [h for h in headers if h], rows
        finally:
            workbook.release_resources()
    if suffix in {".mdb", ".accdb"}:
        try:
            import pyodbc
        except ImportError as exc:
            raise DataImportError("Le connecteur Access ODBC n'est pas installé dans PKANGBAYI.") from exc
        drivers = [d for d in pyodbc.drivers() if "Microsoft Access Driver" in d]
        if not drivers:
            raise DataImportError(
                "Le pilote Microsoft Access ODBC (ACE) est absent. Installez le moteur "
                "Microsoft Access Database Engine compatible avec l'architecture de PKANGBAYI."
            )
        if not table_name or table_name not in list_access_tables(source):
            raise DataImportError("Sélectionnez une table Access existante.")
        connection = pyodbc.connect(
            f"DRIVER={{{drivers[0]}}};DBQ={source};READONLY=1;",
            readonly=True, autocommit=True, timeout=10
        )
        try:
            cursor = connection.cursor()
            escaped = table_name.replace("]", "]]")
            cursor.execute(f"SELECT * FROM [{escaped}]")
            headers = [column[0] for column in cursor.description or []]
            rows = []
            while True:
                batch = cursor.fetchmany(min(1000, limit - len(rows) + 1))
                if not batch:
                    break
                for values in batch:
                    if len(rows) >= limit:
                        raise DataImportError(f"La table dépasse la limite de {limit} lignes.")
                    rows.append(dict(zip(headers, values)))
            return headers, rows
        except Exception as exc:
            if isinstance(exc, DataImportError):
                raise
            raise DataImportError(f"Lecture Access impossible : {exc}") from exc
        finally:
            connection.close()
    raise DataImportError("Format non pris en charge. Utilisez .xlsx, .xls, .csv, .mdb ou .accdb.")


def suggest_mapping(headers: Iterable[str]) -> dict[str, str]:
    """Suggest column mappings by normalized French/English aliases."""
    aliases = {
        "family_name": {"nom", "nom de famille", "family name", "lastname", "surname", "nom complet"},
        "given_names": {"prenom", "prenoms", "prenom(s)", "given names", "firstname", "first name"},
        "other_names": {"postnom", "postnoms", "middle name", "other names"},
        "aliases": {"alias", "aliases", "surnom", "surnoms", "autres noms", "nom usuel"},
        "origin_commune": {"commune d origine", "commune d'origine", "commune origine", "commune de provenance", "origin commune", "commune of origin"},
        "date_of_birth": {"date de naissance", "naissance", "date of birth", "dob"},
        "place_of_birth": {"lieu de naissance", "place of birth"},
        "sex_as_recorded": {"sexe", "sex", "genre"},
        "nationality": {"nationalite", "nationality"},
        "occupation": {"profession", "occupation", "metier"},
        "usual_residence": {"adresse", "residence", "domicile", "usual residence"},
        "file_reference": {"reference dossier", "numero dossier", "n dossier", "dossier penal", "file reference"},
        "opened_at": {"date ouverture", "date du dossier", "date ouverture dossier", "opened at"},
        "case_number": {"numero affaire", "n affaire", "n° affaire", "numero dossier judiciaire", "n° dossier judiciaire", "reference judiciaire", "case number"},
        "jurisdiction_name": {"juridiction", "tribunal", "court", "jurisdiction"},
        "jurisdiction_level": {"niveau juridiction", "degre juridiction", "jurisdiction level"},
        "office_name": {"office", "parquet", "greffe", "chambre", "office name"},
        "prosecutor_or_judge_reference": {"magistrat", "juge", "officier du ministere public", "omp", "prosecutor judge reference"},
        "offence_description_as_received": {"infraction", "faits reproches", "qualification", "offence"},
        "local_file_reference": {"numero ecrou", "n ecrou", "n° ecrou", "n° d ecrou", "numero d ecrou", "reference dossier penal", "reference dossier", "penal file reference"},
        "procedural_role": {"qualite", "role procedural", "qualite procedurale", "procedural role"},
        "valid_from": {"date rattachement", "date de rattachement", "date entree en cause", "date debut role", "valid from"},
    }
    normalized = {_norm(str(header)): str(header) for header in headers}
    result = {}
    for field, choices in aliases.items():
        for choice in choices:
            if _norm(choice) in normalized:
                result[field] = normalized[_norm(choice)]
                break
    return result


def validate_person_rows(rows: Iterable[dict[str, Any]], mapping: dict[str, str]) -> list[dict[str, Any]]:
    """Normalize rows and return per-row errors without modifying the database."""
    if "family_name" not in mapping:
        raise DataImportError("Associez obligatoirement une colonne au champ Nom.")
    normalized = []
    for index, source in enumerate(rows, start=2):
        record = {field: source.get(column) for field, column in mapping.items()
                  if field in PERSON_FIELDS and column}
        errors = []
        record["family_name"] = str(record.get("family_name") or "").strip()
        record["given_names"] = str(record.get("given_names") or "").strip()
        if not record["family_name"]:
            errors.append("Nom manquant")
        for field in ("date_of_birth", "opened_at"):
            if record.get(field) not in (None, ""):
                try:
                    record[field] = _date_value(record[field], field)
                except DataImportError as exc:
                    errors.append(str(exc))
        record["other_names"] = str(record.get("other_names") or "").strip()
        record["aliases"] = str(record.get("aliases") or "").strip()
        record["origin_commune"] = str(record.get("origin_commune") or "").strip()
        record["file_reference"] = str(record.get("file_reference") or "").strip()
        if not record.get("opened_at"):
            errors.append("Date d'ouverture du dossier manquante")
        record["_source_row"] = index
        record["_errors"] = errors
        normalized.append(record)
    return normalized



JUDICIAL_CASE_FIELDS = {
    "case_number", "jurisdiction_name", "jurisdiction_level", "office_name",
    "prosecutor_or_judge_reference", "offence_description_as_received",
    "local_file_reference", "procedural_role", "valid_from", "opened_at",
}


def validate_judicial_case_rows(
    rows: Iterable[dict[str, Any]], mapping: dict[str, str]
) -> list[dict[str, Any]]:
    """Validate historical case metadata and explicit person/file links."""
    required = {
        "case_number", "jurisdiction_name", "local_file_reference",
        "procedural_role", "valid_from",
    }
    missing = required - set(mapping)
    if missing:
        raise DataImportError("Champs obligatoires non associés : " + ", ".join(sorted(missing)))
    normalized = []
    for index, source in enumerate(rows, start=2):
        record = {
            field: source.get(column)
            for field, column in mapping.items()
            if field in JUDICIAL_CASE_FIELDS and column
        }
        errors = []
        for field in ("case_number", "jurisdiction_name", "local_file_reference", "procedural_role"):
            record[field] = str(record.get(field) or "").strip()
            if not record[field]:
                errors.append(f"Champ obligatoire manquant : {field}")
        for field in ("valid_from", "opened_at"):
            if record.get(field) not in (None, ""):
                try:
                    record[field] = _date_value(record[field], field)
                except DataImportError as exc:
                    errors.append(str(exc))
        if not record.get("valid_from"):
            errors.append("Date de rattachement procédural manquante")
        for field in ("jurisdiction_level", "office_name", "prosecutor_or_judge_reference",
                      "offence_description_as_received"):
            record[field] = str(record.get(field) or "").strip()
        record["_source_row"] = index
        record["_source_values"] = dict(source)
        record["_errors"] = errors
        normalized.append(record)
    return normalized


def import_judicial_case_rows(
    connection: sqlite3.Connection, *, facility_id: str, actor_id: str,
    reason: str, source_name: str, rows: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Import historical case descriptions and attach them only by exact file reference.

    This routine does not create decisions, detention titles, admissions, releases,
    or legal status. Existing case records are reused without overwriting their data.
    Every source row is preserved in import_batch_rows.details for later traceability.
    """
    from app.database.connection import new_id
    from app.services.title_workflow import _audit

    require_permissions(connection, actor_id, {"judicial_case.import"})
    if not reason.strip():
        raise DataImportError("Le motif de l'importation est obligatoire.")
    if connection.execute(
        "SELECT 1 FROM facilities WHERE id=? AND active=1", (facility_id,)
    ).fetchone() is None:
        raise DataImportError("Établissement introuvable ou inactif.")
    prepared = list(rows)
    if not prepared:
        raise DataImportError("La source ne contient aucune ligne à importer.")
    if any(row.get("_errors") for row in prepared):
        raise DataImportError("Corrigez les erreurs de validation avant de confirmer l'importation.")

    batch_id = new_id()
    now = datetime.now(timezone.utc).isoformat()
    imported, duplicates = [], []
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute(
            """INSERT INTO import_batches
               (id, source_name, source_type, actor_id, started_at, status, reason)
               VALUES (?, ?, ?, ?, ?, 'running', ?)""",
            (batch_id, Path(source_name).name, Path(source_name).suffix.lower().lstrip("."),
             actor_id, now, reason.strip()),
        )
        for record in prepared:
            source_row = int(record["_source_row"])
            source_values = {
                key: (value.isoformat() if isinstance(value, (date, datetime)) else value)
                for key, value in record.items() if not key.startswith("_")
            }
            file_row = connection.execute(
                """SELECT pf.id AS penal_file_id, pf.person_id
                   FROM penal_files pf
                   WHERE pf.facility_id=? AND pf.local_file_reference=?""",
                (facility_id, record["local_file_reference"]),
            ).fetchone()
            if file_row is None:
                raise DataImportError(
                    f"Ligne {source_row} : référence de dossier inconnue dans l'établissement sélectionné."
                )

            case = connection.execute(
                """SELECT id FROM judicial_cases
                   WHERE case_number=? AND jurisdiction_name=?
                     AND COALESCE(office_name,'')=COALESCE(?,'')
                   LIMIT 1""",
                (record["case_number"], record["jurisdiction_name"], record.get("office_name") or None),
            ).fetchone()
            created_case = case is None
            case_id = new_id() if created_case else case["id"]
            if created_case:
                connection.execute(
                    """INSERT INTO judicial_cases
                       (id, case_number, jurisdiction_name, jurisdiction_level, office_name,
                        prosecutor_or_judge_reference, offence_description_as_received,
                        case_state, opened_at, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 'imported_unverified', ?, ?)""",
                    (case_id, record["case_number"], record["jurisdiction_name"],
                     record.get("jurisdiction_level") or None, record.get("office_name") or None,
                     record.get("prosecutor_or_judge_reference") or None,
                     record.get("offence_description_as_received") or None,
                     record.get("opened_at") or None, now),
                )

            existing_link = connection.execute(
                """SELECT id FROM person_cases
                   WHERE person_id=? AND judicial_case_id=? AND procedural_role=? AND valid_from=?""",
                (file_row["person_id"], case_id, record["procedural_role"], record["valid_from"]),
            ).fetchone()
            if existing_link:
                duplicates.append(source_row)
                outcome = "duplicate"
                link_id = existing_link["id"]
            else:
                link_id = new_id()
                connection.execute(
                    """INSERT INTO person_cases
                       (id, person_id, judicial_case_id, procedural_role, valid_from, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (link_id, file_row["person_id"], case_id, record["procedural_role"],
                     record["valid_from"], now),
                )
                imported.append(case_id)
                outcome = "imported"

            details = {
                "source_values": source_values,
                "raw_source_row": record.get("_source_values", {}),
                "matched_person_id": file_row["person_id"],
                "matched_penal_file_id": file_row["penal_file_id"],
                "judicial_case_id": case_id,
                "person_case_link_id": link_id,
                "case_created": created_case,
            }
            connection.execute(
                """INSERT INTO import_batch_rows(batch_id, source_row, outcome, entity_id, details)
                   VALUES (?, ?, ?, ?, ?)""",
                (batch_id, source_row, outcome, case_id,
                 json.dumps(details, ensure_ascii=False, sort_keys=True, default=str)),
            )

        status = "completed_with_duplicates" if duplicates else "completed"
        summary = {
            "examined": len(prepared), "imported": len(imported),
            "duplicates": len(duplicates), "source_name": Path(source_name).name,
        }
        digest = hashlib.sha256(
            json.dumps(summary, sort_keys=True).encode("utf-8")
        ).hexdigest()
        finished = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """UPDATE import_batches SET finished_at=?, status=?, rows_examined=?,
               rows_imported=?, rows_duplicated=? WHERE id=?""",
            (finished, status, len(prepared), len(imported), len(duplicates), batch_id),
        )
        _audit(connection, actor_id, "judicial_case.import", "import_batch",
               batch_id, reason.strip(), digest, finished)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {
        "batch_id": batch_id, "examined": len(prepared),
        "imported": len(imported), "duplicates": len(duplicates),
        "imported_case_ids": imported, "duplicate_source_rows": duplicates,
    }

def import_person_rows(connection: sqlite3.Connection, *, facility_id: str,
                       actor_id: str, reason: str, source_name: str,
                       rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Import persons and individual files atomically; exact duplicates are skipped.

    Judicial titles, admissions and releases are never inferred from a spreadsheet.
    Each requires its own source document and the application's human-verification flow.
    """
    from app.database.connection import new_id
    from app.services.title_workflow import _audit

    require_permissions(connection, actor_id, {"person.register"})
    if not reason.strip():
        raise DataImportError("Le motif de l'importation est obligatoire.")
    if connection.execute("SELECT 1 FROM facilities WHERE id=? AND active=1", (facility_id,)).fetchone() is None:
        raise DataImportError("Établissement introuvable ou inactif.")
    prepared = list(rows)
    if any(r.get("_errors") for r in prepared):
        raise DataImportError("Corrigez les erreurs de validation avant de confirmer l'importation.")
    batch_id = new_id()
    now = datetime.now(timezone.utc).isoformat()
    imported, duplicates = [], []
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute(
            """INSERT INTO import_batches
               (id, source_name, source_type, actor_id, started_at, status, reason)
               VALUES (?, ?, ?, ?, ?, 'running', ?)""",
            (batch_id, Path(source_name).name, Path(source_name).suffix.lower().lstrip("."),
             actor_id, now, reason.strip())
        )
        for record in prepared:
            family, given = record["family_name"], record.get("given_names", "")
            dob = record.get("date_of_birth") or None
            duplicate = connection.execute(
                """SELECT id FROM persons
                   WHERE lower(trim(family_name))=lower(trim(?))
                     AND lower(trim(given_names))=lower(trim(?))
                     AND COALESCE(date_of_birth,'')=COALESCE(?,'') LIMIT 1""",
                (family, given, dob)
            ).fetchone()
            if duplicate:
                duplicates.append(record["_source_row"])
                connection.execute(
                    """INSERT INTO import_batch_rows(batch_id, source_row, outcome, details)
                       VALUES (?, ?, 'duplicate', ?)""",
                    (batch_id, record["_source_row"],
                     f"Personne potentiellement déjà présente : {duplicate['id']}")
                )
                continue
            person_id, file_id = new_id(), new_id()
            file_ref = record.get("file_reference") or f"IMPORT-{batch_id[:8]}-{record['_source_row']}"
            connection.execute(
                """INSERT INTO persons
                   (id, family_name, given_names, other_names, aliases, date_of_birth,
                    date_of_birth_precision, place_of_birth, sex_as_recorded,
                    nationality, occupation, usual_residence, origin_commune,
                    created_at, created_by)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (person_id, family, given, record.get("other_names") or None,
                 record.get("aliases") or None, dob,
                 "exact" if dob else "unknown", record.get("place_of_birth") or None,
                 record.get("sex_as_recorded") or None, record.get("nationality") or None,
                 record.get("occupation") or None, record.get("usual_residence") or None,
                 record.get("origin_commune") or None, now, actor_id)
            )
            connection.execute(
                """INSERT INTO penal_files
                   (id, person_id, facility_id, local_file_reference, opened_at, created_by)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (file_id, person_id, facility_id, file_ref, record.get("opened_at") or now[:10], actor_id)
            )
            imported.append(person_id)
            connection.execute(
                """INSERT INTO import_batch_rows(batch_id, source_row, outcome, entity_id)
                   VALUES (?, ?, 'imported', ?)""",
                (batch_id, record["_source_row"], person_id)
            )
        status = "completed_with_duplicates" if duplicates else "completed"
        summary = {"examined": len(prepared), "imported": len(imported),
                   "duplicates": len(duplicates), "source_name": Path(source_name).name}
        digest = hashlib.sha256(json.dumps(summary, sort_keys=True).encode("utf-8")).hexdigest()
        finished = datetime.now(timezone.utc).isoformat()
        connection.execute(
            """UPDATE import_batches SET finished_at=?, status=?, rows_examined=?,
               rows_imported=?, rows_duplicated=? WHERE id=?""",
            (finished, status, len(prepared), len(imported), len(duplicates), batch_id)
        )
        _audit(connection, actor_id, "data.import", "import_batch", batch_id,
               reason.strip(), digest, finished)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    return {"batch_id": batch_id, "examined": len(prepared), "imported": len(imported),
            "duplicates": len(duplicates), "imported_person_ids": imported,
            "duplicate_source_rows": duplicates}
