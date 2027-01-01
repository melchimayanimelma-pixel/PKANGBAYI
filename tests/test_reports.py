import pytest

from app.database import initialize_database, open_database
from app.database.connection import new_id
from app.services.account_management import ensure_default_roles
from app.services.reports import build_report, ReportError
from app.services.security import AuthorizationError


def seed(tmp_path):
    path = tmp_path / "reports.sqlite3"
    initialize_database(path)
    db = open_database(path)
    ensure_default_roles(db)
    actor = new_id()
    db.execute("INSERT INTO user_accounts(id,username,password_hash,display_name,created_at) VALUES(?,?,?,?,?)",
               (actor, "report-user", "hash", "Utilisateur rapport", "2026-01-01T00:00:00Z"))
    role = db.execute("SELECT id FROM roles WHERE role_code='greffier'").fetchone()["id"]
    db.execute("INSERT INTO user_roles(user_id,role_id) VALUES(?,?)", (actor,role))
    facility, person, penal, doc, title, committal = [new_id() for _ in range(6)]
    db.execute("INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)",
               (facility,"Établissement fictif","civil","2026-01-01T00:00:00Z"))
    db.execute("INSERT INTO persons(id,family_name,given_names,created_at) VALUES(?,?,?,?)",
               (person,"TEST","Jean","2026-01-01T00:00:00Z"))
    db.execute("INSERT INTO penal_files(id,person_id,facility_id,local_file_reference,opened_at) VALUES(?,?,?,?,?)",
               (penal,person,facility,"DOS-TEST","2026-01-01T00:00:00Z"))
    db.execute("""INSERT INTO documents(id,owner_entity_type,owner_entity_id,document_category,
                  original_filename,stored_relative_path,size_bytes,sha256,received_at,uploaded_at,verification_status)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (doc,"title",title,"titre","source.pdf","test.bin",10,"a"*64,
                "2026-01-01T00:00:00Z","2026-01-01T00:00:00Z","verified"))
    db.execute("""INSERT INTO detention_titles(id,person_id,title_type,title_reference,issuing_authority,
                  received_at,valid_until,title_status,source_document_id,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?)""",
               (title,person,"mandat","T-01","Autorité fictive","2026-01-01T00:00:00Z",
                "2027-02-01","confirmed",doc,"2026-01-01T00:00:00Z"))
    db.execute("""INSERT INTO committal_records(id,facility_id,person_id,penal_file_id,detention_title_id,
                  register_number,admitted_at,registered_at,status,register_entry_snapshot,created_at)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (committal,facility,person,penal,title,1,"2026-01-15T09:00:00+01:00",
                "2026-01-15T09:05:00+01:00","registered","{}","2026-01-15T09:05:00+01:00"))
    db.execute("""INSERT INTO greffe_operations
                  (id,operation_type,person_id,penal_file_id,occurred_at,recorded_at,
                   reference,origin,destination,details,recorded_by)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
               (new_id(),"transfer",person,penal,"2026-01-20T10:00:00+01:00",
                "2026-01-20T10:05:00+01:00","TR-01","Site A","Site B",
                "Mouvement fictif de test",actor))
    db.commit()
    return db, actor, person, penal, facility


def test_active_detainees_report_is_read_only_and_has_expected_row(tmp_path):
    db, actor, person, penal, facility = seed(tmp_path)
    try:
        report = build_report(db, actor_id=actor, report_type="active_detainees")
        assert report["count"] == 1
        assert report["rows"][0][0] == 1
        assert report["rows"][0][1] == "TEST"
        assert db.execute("SELECT COUNT(*) FROM committal_records").fetchone()[0] == 1
    finally:
        db.close()


def test_admissions_report_date_range_filters_rows(tmp_path):
    db, actor, *_ = seed(tmp_path)
    try:
        assert build_report(db, actor_id=actor, report_type="admissions",
                            start_date="2026-02-01")["count"] == 0
        assert build_report(db, actor_id=actor, report_type="admissions",
                            start_date="2026-01-01", end_date="2026-01-31")["count"] == 1
    finally:
        db.close()


def test_reports_require_permission(tmp_path):
    db, actor, *_ = seed(tmp_path)
    try:
        db.execute("""DELETE FROM role_permissions WHERE role_id=(SELECT id FROM roles WHERE role_code='greffier')
                      AND permission_id=(SELECT id FROM permissions WHERE permission_code='reports.view')""")
        with pytest.raises(AuthorizationError):
            build_report(db, actor_id=actor, report_type="admissions")
    finally:
        db.close()


def test_invalid_report_and_date_range_are_rejected(tmp_path):
    db, actor, *_ = seed(tmp_path)
    try:
        with pytest.raises(ReportError):
            build_report(db, actor_id=actor, report_type="unknown")
        with pytest.raises(ReportError):
            build_report(db, actor_id=actor, report_type="admissions",
                         start_date="2027-02-01", end_date="2027-01-01")
    finally:
        db.close()


def test_expiring_titles_report_respects_date_window(tmp_path):
    db, actor, *_ = seed(tmp_path)
    try:
        report = build_report(db, actor_id=actor, report_type="expiring_titles",
                              start_date="2027-01-01", end_date="2027-02-28")
        assert report["count"] == 1
        assert report["rows"][0][2] == "T-01"
    finally:
        db.close()


def test_greffe_operations_report_lists_fact_without_changing_status(tmp_path):
    db, actor, *_ = seed(tmp_path)
    try:
        report = build_report(db, actor_id=actor, report_type="greffe_operations",
                              start_date="2026-01-01", end_date="2026-01-31")
        assert report["count"] == 1
        assert report["rows"][0][1] == "transfer"
        assert report["rows"][0][6:8] == ("Site A", "Site B")
        assert db.execute("SELECT file_state FROM penal_files").fetchone()[0] == "active"
    finally:
        db.close()


def test_csv_export_cells_neutralize_spreadsheet_formulas():
    from app.ui.reports_dialog import ReportsDialog
    assert ReportsDialog._safe_csv_cell("=HYPERLINK('x')").startswith("'=")
    assert ReportsDialog._safe_csv_cell("  +1+1").startswith("'")
    assert ReportsDialog._safe_csv_cell("Nom normal") == "Nom normal"
    assert ReportsDialog._safe_csv_cell(None) == ""


def test_print_html_escapes_untrusted_report_values():
    from app.ui.reports_dialog import ReportsDialog
    report = {"title": "<script>alert(1)</script>", "headers": ["Nom"],
              "rows": [("<img src=x onerror=alert(1)>",)], "count": 1,
              "start_date": None, "end_date": None}
    html = ReportsDialog.report_html(report)
    assert "<script>" not in html
    assert "<img" not in html
    assert "&lt;script&gt;" in html
    assert "&lt;img" in html
