"""Read-only, permission-gated operational reports for the prison registry."""
from __future__ import annotations

import sqlite3
from datetime import date
from app.services.security import require_permissions


class ReportError(ValueError):
    """Invalid report request or date range."""


REPORTS = {
    "active_detainees": ("Personnes actuellement inscrites", [
        "N° écrou", "Nom", "Postnom", "Prénom(s)", "Référence dossier",
        "Date admission", "Référence titre", "Statut"
    ]),
    "admissions": ("Admissions enregistrées", [
        "N° écrou", "Nom", "Postnom", "Prénom(s)", "Référence dossier",
        "Date admission", "Autorité indiquée", "Référence titre", "Statut"
    ]),
    "expiring_titles": ("Titres confirmés arrivant à échéance", [
        "Nom", "Prénom(s)", "Référence titre", "Autorité émettrice",
        "Valide jusqu'au", "Référence dossier"
    ]),
    "greffe_operations": ("Opérations consignées par le greffe", [
        "Date de l'opération", "Type", "Nom", "Prénom(s)", "Référence dossier",
        "Référence opération", "Origine", "Destination", "Description"
    ]),
}


def _validate_dates(start_date: str | None, end_date: str | None) -> None:
    try:
        start = date.fromisoformat(start_date) if start_date else None
        end = date.fromisoformat(end_date) if end_date else None
    except (TypeError, ValueError) as exc:
        raise ReportError("Les dates doivent être au format AAAA-MM-JJ.") from exc
    if start and end and start > end:
        raise ReportError("La date de début doit précéder la date de fin.")


def _date_clause(column: str, start_date: str | None, end_date: str | None):
    clauses = []
    params = []
    if start_date:
        clauses.append(f"date({column}) >= date(?)")
        params.append(start_date)
    if end_date:
        clauses.append(f"date({column}) <= date(?)")
        params.append(end_date)
    return (" AND " + " AND ".join(clauses) if clauses else ""), params


def build_report(connection: sqlite3.Connection, *, actor_id: str,
                 report_type: str, start_date: str | None = None,
                 end_date: str | None = None) -> dict:
    """Return a read-only report; no status or legal decision is inferred."""
    require_permissions(connection, actor_id, {"reports.view"})
    if report_type not in REPORTS:
        raise ReportError("Type de rapport inconnu.")
    _validate_dates(start_date, end_date)
    title, headers = REPORTS[report_type]

    if report_type in ("active_detainees", "admissions"):
        date_sql, params = _date_clause("c.admitted_at", start_date, end_date)
        status_sql = "c.status IN ('registered','corrected')" if report_type == "active_detainees" else "1=1"
        sql = f"""SELECT c.register_number,p.family_name,p.other_names,p.given_names,
                         pf.local_file_reference,c.admitted_at,c.admission_authority,
                         t.title_reference,c.status
                  FROM committal_records c
                  JOIN persons p ON p.id=c.person_id
                  JOIN penal_files pf ON pf.id=c.penal_file_id
                  JOIN detention_titles t ON t.id=c.detention_title_id
                  WHERE {status_sql}{date_sql}
                  ORDER BY c.register_number"""
        rows = connection.execute(sql, params).fetchall()
        if report_type == "active_detainees":
            data = [(r["register_number"],r["family_name"],r["other_names"] or "",
                     r["given_names"],r["local_file_reference"],r["admitted_at"],
                     r["title_reference"],r["status"]) for r in rows]
        else:
            data = [(r["register_number"],r["family_name"],r["other_names"] or "",
                     r["given_names"],r["local_file_reference"],r["admitted_at"],
                     r["admission_authority"] or "",r["title_reference"],r["status"]) for r in rows]
    elif report_type == "expiring_titles":
        date_sql, params = _date_clause("t.valid_until", start_date, end_date)
        sql = f"""SELECT p.family_name,p.given_names,t.title_reference,
                         t.issuing_authority,t.valid_until,
                         COALESCE((SELECT pf.local_file_reference FROM penal_files pf
                                   WHERE pf.person_id=p.id ORDER BY pf.opened_at DESC LIMIT 1),'') AS file_reference
                  FROM detention_titles t JOIN persons p ON p.id=t.person_id
                  WHERE t.title_status='confirmed' AND t.valid_until IS NOT NULL{date_sql}
                  ORDER BY t.valid_until"""
        rows = connection.execute(sql, params).fetchall()
        data = [tuple(r) for r in rows]
    else:
        date_sql, params = _date_clause("g.occurred_at", start_date, end_date)
        sql = f"""SELECT g.occurred_at,g.operation_type,p.family_name,p.given_names,
                         pf.local_file_reference,g.reference,g.origin,g.destination,g.details
                  FROM greffe_operations g JOIN persons p ON p.id=g.person_id
                  JOIN penal_files pf ON pf.id=g.penal_file_id
                  WHERE 1=1{date_sql} ORDER BY g.occurred_at"""
        rows = connection.execute(sql, params).fetchall()
        data = [tuple(r) for r in rows]

    return {"report_type": report_type, "title": title, "headers": headers,
            "rows": data, "count": len(data), "start_date": start_date,
            "end_date": end_date}
