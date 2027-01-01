import sys
from types import SimpleNamespace

import pytest

from app.services.data_import import DataImportError, list_access_tables, list_excel_sheets, read_source


def test_csv_reader_handles_utf8_bom_and_semicolon_delimiter(tmp_path):
    source = tmp_path / "historique.csv"
    source.write_text("\ufeffNom;Prénom;Date d'entrée\nKASEREKA;Jean;01/02/2020\n", encoding="utf-8")
    headers, rows = read_source(source)
    assert headers == ["Nom", "Prénom", "Date d'entrée"]
    assert rows == [{"Nom": "KASEREKA", "Prénom": "Jean", "Date d'entrée": "01/02/2020"}]


def test_xlsx_reader_lists_sheets_and_reads_selected_sheet(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    source = tmp_path / "archives.xlsx"
    workbook = openpyxl.Workbook()
    first = workbook.active
    first.title = "Personnes"
    first.append(["Nom", "Prénom", "Date d'entrée"])
    first.append(["KASEREKA", "Jean", "2020-02-01"])
    second = workbook.create_sheet("Historique")
    second.append(["Référence", "Observation"])
    second.append(["DOS-001", "Valeur fictive"])
    workbook.save(source)
    workbook.close()

    assert list_excel_sheets(source) == ["Personnes", "Historique"]
    headers, rows = read_source(source, sheet_name="Historique")
    assert headers == ["Référence", "Observation"]
    assert rows == [{"Référence": "DOS-001", "Observation": "Valeur fictive"}]


def test_xlsx_rejects_unknown_sheet(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    source = tmp_path / "archives.xlsx"
    workbook = openpyxl.Workbook()
    workbook.active.append(["Nom"])
    workbook.save(source)
    workbook.close()
    with pytest.raises(DataImportError, match="feuille Excel sélectionnée"):
        read_source(source, sheet_name="inexistante")


def test_access_reports_missing_ace_driver(tmp_path, monkeypatch):
    source = tmp_path / "archives.accdb"
    source.write_bytes(b"fichier Access fictif")
    fake = SimpleNamespace(drivers=lambda: [], connect=lambda *args, **kwargs: None)
    monkeypatch.setitem(sys.modules, "pyodbc", fake)
    with pytest.raises(DataImportError, match="pilote Microsoft Access ODBC"):
        list_access_tables(source)


def test_access_reader_uses_read_only_connection_and_preserves_source(tmp_path, monkeypatch):
    source = tmp_path / "archives.mdb"
    original = b"contenu Access fictif immuable"
    source.write_bytes(original)
    calls = []

    class Cursor:
        description = None
        def tables(self):
            return [SimpleNamespace(table_name="Detenus", table_type="TABLE")]
        def execute(self, statement):
            assert statement == "SELECT * FROM [Detenus]"
            self.description = [("Nom",), ("Prénom",)]
            self._rows = [("KASEREKA", "Jean")]
            return self
        def fetchmany(self, size):
            rows = getattr(self, "_rows", [])
            self._rows = []
            return rows
    class Connection:
        def __init__(self):
            self._cursor = Cursor()
        def cursor(self):
            return self._cursor
        def close(self):
            pass
    def connect(connection_string, **kwargs):
        calls.append((connection_string, kwargs))
        return Connection()

    fake = SimpleNamespace(drivers=lambda: ["Microsoft Access Driver (*.mdb, *.accdb)"], connect=connect)
    monkeypatch.setitem(sys.modules, "pyodbc", fake)

    assert list_access_tables(source) == ["Detenus"]
    headers, rows = read_source(source, table_name="Detenus")
    assert headers == ["Nom", "Prénom"]
    assert rows == [{"Nom": "KASEREKA", "Prénom": "Jean"}]
    assert len(calls) == 3  # table discovery, validation and read
    assert all("READONLY=1" in call[0] and call[1].get("readonly") is True for call in calls)
    assert source.read_bytes() == original
