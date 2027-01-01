from __future__ import annotations

import csv
from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QHeaderView, QFrame
)
from PySide2.QtCore import QDate
from app.database import open_database
from app.services.reports import build_report, ReportError


class ReportsDialog(QDialog):
    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.current_user = current_user or {}
        self.report = None
        self.setWindowTitle("PKANGBAYI | Rapports du greffe")
        self.resize(1320, 800)
        self.setMinimumSize(980, 620)
        root = QVBoxLayout(self)
        heading = QLabel("Rapports du greffe")
        heading.setStyleSheet("font-size:34px;font-weight:800;color:#173b66;")
        intro = QLabel("Consultation et export des données enregistrées. Les rapports ne prononcent aucune décision.")
        intro.setWordWrap(True)
        intro.setStyleSheet("font-size:17px;color:#52647d;")
        root.addWidget(heading)
        root.addWidget(intro)
        filters = QHBoxLayout()
        self.kind = QComboBox()
        self.kind.addItem("Personnes actuellement inscrites", "active_detainees")
        self.kind.addItem("Admissions enregistrées", "admissions")
        self.kind.addItem("Titres confirmés à échéance", "expiring_titles")
        self.kind.addItem("Mouvements, incidents et archives", "greffe_operations")
        self.start = QDateEdit()
        self.start.setCalendarPopup(True)
        self.start.setDisplayFormat("dd/MM/yyyy")
        self.start.setMinimumDate(QDate(2000, 1, 1))
        self.start.setSpecialValueText("Sans début")
        self.start.setDate(QDate(2000, 1, 1))
        self.end = QDateEdit()
        self.end.setCalendarPopup(True)
        self.end.setDisplayFormat("dd/MM/yyyy")
        self.end.setMaximumDate(QDate(7999, 12, 31))
        self.end.setSpecialValueText("Sans fin")
        self.end.setDate(QDate(7999, 12, 31))
        run = QPushButton("Générer")
        run.clicked.connect(self.generate)
        filters.addWidget(QLabel("Rapport :"))
        filters.addWidget(self.kind, 2)
        filters.addWidget(QLabel("Du :"))
        filters.addWidget(self.start)
        filters.addWidget(QLabel("Au :"))
        filters.addWidget(self.end)
        filters.addWidget(run)
        root.addLayout(filters)
        self.table = QTableWidget(0, 0)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table, 1)
        footer = QHBoxLayout()
        self.count = QLabel("Choisissez un rapport puis cliquez sur Générer.")
        self.export = QPushButton("Exporter en CSV")
        self.export.setEnabled(False)
        self.export.clicked.connect(self.export_csv)
        close = QPushButton("Fermer")
        close.clicked.connect(self.accept)
        footer.addWidget(self.count)
        footer.addStretch()
        footer.addWidget(self.export)
        footer.addWidget(close)
        root.addLayout(footer)
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;font-family:'Segoe UI';}
            QComboBox,QDateEdit{background:white;border:1px solid #ccd6e3;border-radius:7px;padding:10px;min-height:38px;font-size:16px;}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:10px 16px;min-height:40px;font-size:16px;font-weight:600;}
            QTableWidget{background:white;alternate-background-color:#f7f9fc;border:1px solid #dfe6ef;gridline-color:#e8edf3;font-size:16px;}
            QHeaderView::section{background:#eaf0f7;color:#263b56;padding:12px;border:none;font-size:15px;font-weight:700;}
        """)
        self.generate()

    def _date_value(self, widget, empty):
        value = widget.date()
        return None if value == empty else value.toString("yyyy-MM-dd")

    def generate(self):
        start = self._date_value(self.start, QDate(2000, 1, 1))
        end = self._date_value(self.end, QDate(7999, 12, 31))
        db = open_database(self.database_path)
        try:
            self.report = build_report(db, actor_id=self.current_user.get("id", ""),
                                       report_type=self.kind.currentData(),
                                       start_date=start, end_date=end)
        except (ReportError, PermissionError) as exc:
            QMessageBox.warning(self, "Rapport indisponible", str(exc))
            return
        finally:
            db.close()
        self.table.clear()
        self.table.setColumnCount(len(self.report["headers"]))
        self.table.setHorizontalHeaderLabels(self.report["headers"])
        rows = self.report["rows"]
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                self.table.setItem(row_index, column_index,
                                   QTableWidgetItem("" if value is None else str(value)))
        self.count.setText(f"{self.report['title']} — {len(rows)} ligne(s).")
        self.export.setEnabled(True)

    @staticmethod
    def _safe_csv_cell(value):
        text = "" if value is None else str(value)
        # Prevent spreadsheet formula execution when opening exported CSV files.
        if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
            return "'" + text
        return text

    def export_csv(self):
        if not self.report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le rapport", "rapport_pkangbayi.csv", "Fichiers CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.writer(stream, delimiter=";")
                writer.writerow(self.report["headers"])
                writer.writerows([
                    [self._safe_csv_cell(value) for value in row]
                    for row in self.report["rows"]
                ])
            QMessageBox.information(self, "Export terminé", "Le rapport CSV a été enregistré.")
        except OSError as exc:
            QMessageBox.critical(self, "Erreur d'export", str(exc))


def open_reports(database_path: str, current_user: dict, parent=None):
    ReportsDialog(database_path, current_user, parent).exec_()
