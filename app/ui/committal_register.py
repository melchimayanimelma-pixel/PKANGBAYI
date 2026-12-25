from __future__ import annotations

import csv
from pathlib import Path

from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QHeaderView, QFrame
)
from app.database import open_database


class CommittalRegisterDialog(QDialog):
    """Recherche, consultation et export du registre d'écrou."""

    def __init__(self, database_path: str, parent=None) -> None:
        super().__init__(parent)
        self.database_path = database_path
        self.records = []
        self.setWindowTitle("PKANGBAYI | Registre d'écrou")
        self.resize(1180, 760)
        self.setMinimumSize(980, 640)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)

        title = QLabel("Registre d'écrou")
        title.setObjectName("title")
        intro = QLabel("Rechercher, filtrer, consulter et exporter les admissions enregistrées.")
        intro.setObjectName("intro")
        root.addWidget(title)
        root.addWidget(intro)

        metrics = QHBoxLayout()
        self.total = self.metric(metrics, "Admissions enregistrées")
        self.active = self.metric(metrics, "Dossiers actifs")
        self.closed = self.metric(metrics, "Dossiers clôturés")
        root.addLayout(metrics)

        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher par numéro, nom, référence du titre ou dossier pénal...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        self.status = QComboBox()
        self.status.addItem("Tous les statuts", "")
        self.status.addItem("Enregistrées", "registered")
        self.status.addItem("Corrigées", "corrected")
        self.status.addItem("Clôturées", "closed")
        self.status.currentIndexChanged.connect(self.refresh)
        refresh = QPushButton("Actualiser")
        refresh.clicked.connect(self.refresh)
        export = QPushButton("Exporter CSV")
        export.clicked.connect(self.export_csv)
        filters.addWidget(self.search, 1)
        filters.addWidget(self.status)
        filters.addWidget(refresh)
        filters.addWidget(export)
        root.addLayout(filters)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "N° écrou", "Nom et postnom", "Prénom(s)", "Admission",
            "Référence du titre", "Dossier pénal", "Statut"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(self.details)
        root.addWidget(self.table, 1)

        footer = QHBoxLayout()
        self.result = QLabel("")
        self.result.setObjectName("intro")
        footer.addWidget(self.result)
        footer.addStretch()
        details = QPushButton("Consulter la fiche")
        details.clicked.connect(self.details)
        close = QPushButton("Fermer")
        close.clicked.connect(self.close)
        footer.addWidget(details)
        footer.addWidget(close)
        root.addLayout(footer)

        self.setStyleSheet("""
            QDialog { background:#f4f6fa; color:#17243a; font-family:"Segoe UI"; }
            QLabel#title { color:#15243a; font-size:26px; font-weight:800; }
            QLabel#intro { color:#687990; font-size:13px; }
            QFrame#metric { background:white; border:1px solid #dfe6ef; border-radius:9px; }
            QLabel#metricCaption { color:#687990; font-size:12px; }
            QLabel#metricValue { color:#173b66; font-size:22px; font-weight:800; }
            QLineEdit,QComboBox { background:white; border:1px solid #ccd6e3; border-radius:7px; padding:9px; min-height:25px; font-size:13px; }
            QPushButton { background:white; color:#24466f; border:1px solid #cbd6e4; border-radius:7px; padding:9px 13px; font-size:13px; font-weight:600; }
            QPushButton:hover { background:#eaf1fb; }
            QTableWidget { background:white; alternate-background-color:#f7f9fc; border:1px solid #dfe6ef; border-radius:8px; gridline-color:#e8edf3; font-size:13px; }
            QHeaderView::section { background:#eaf0f7; color:#263b56; padding:10px; border:none; font-size:12px; font-weight:700; }
        """)
        self.refresh()

    def metric(self, row, caption):
        frame = QFrame()
        frame.setObjectName("metric")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(15, 10, 15, 10)
        label = QLabel(caption)
        label.setObjectName("metricCaption")
        value = QLabel("0")
        value.setObjectName("metricValue")
        layout.addWidget(label)
        layout.addWidget(value)
        frame.value_label = value
        row.addWidget(frame)
        return frame

    def refresh(self, *_args):
        try:
            db = open_database(self.database_path)
            try:
                rows = db.execute(
                    """SELECT c.id, c.register_number, c.admitted_at, c.registered_at,
                              c.admission_authority, c.status, c.paper_register_volume,
                              c.paper_page, p.family_name, p.given_names, p.other_names,
                              pf.local_file_reference, t.title_reference, t.title_type,
                              t.issuing_authority, t.valid_until
                       FROM committal_records c
                       JOIN persons p ON p.id=c.person_id
                       JOIN penal_files pf ON pf.id=c.penal_file_id
                       JOIN detention_titles t ON t.id=c.detention_title_id
                       ORDER BY c.register_number DESC"""
                ).fetchall()
            finally:
                db.close()
        except Exception as exc:
            QMessageBox.critical(self, "Erreur", f"Lecture du registre impossible.\n\n{exc}")
            return

        self.total.value_label.setText(str(len(rows)))
        self.active.value_label.setText(str(sum(r["status"] in ("registered", "corrected") for r in rows)))
        self.closed.value_label.setText(str(sum(r["status"] == "closed" for r in rows)))
        query = self.search.text().strip().casefold()
        status = self.status.currentData()
        self.records = []
        for row in rows:
            if status and row["status"] != status:
                continue
            haystack = " ".join(str(row[k] or "") for k in (
                "register_number", "family_name", "given_names", "other_names",
                "local_file_reference", "title_reference", "admission_authority"
            )).casefold()
            if query and query not in haystack:
                continue
            self.records.append(dict(row))

        self.table.setRowCount(len(self.records))
        for i, r in enumerate(self.records):
            family = " ".join(x for x in (r["family_name"], r["other_names"]) if x)
            values = [
                str(r["register_number"]), family, r["given_names"] or "—",
                (r["admitted_at"] or "")[:10], r["title_reference"] or "—",
                r["local_file_reference"] or "—", self.status_text(r["status"])
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(i, col, item)
        self.result.setText(f"{len(self.records)} résultat(s). Double-cliquez sur une ligne pour consulter la fiche.")

    @staticmethod
    def status_text(value):
        return {"registered":"Enregistrée", "corrected":"Corrigée", "closed":"Clôturée", "draft":"Brouillon"}.get(value, value)

    def details(self, *_args):
        i = self.table.currentRow()
        if i < 0 or i >= len(self.records):
            QMessageBox.information(self, "Sélection", "Sélectionnez une inscription dans le tableau.")
            return
        r = self.records[i]
        lines = [
            f"Numéro d'écrou : {r['register_number']}",
            f"Identité : {r['family_name']} {r['other_names'] or ''} {r['given_names'] or ''}".strip(),
            f"Date d'admission : {r['admitted_at']}",
            f"Date d'enregistrement : {r['registered_at']}",
            f"Autorité d'admission : {r['admission_authority'] or 'Non renseignée'}",
            f"Titre : {r['title_type']} — {r['title_reference']}",
            f"Autorité émettrice : {r['issuing_authority']}",
            f"Validité jusqu'au : {r['valid_until'] or 'Non précisée'}",
            f"Dossier pénal : {r['local_file_reference']}",
            f"Volume du registre papier : {r['paper_register_volume'] or 'Non renseigné'}",
            f"Page papier : {r['paper_page'] or 'Non renseignée'}",
            f"Statut : {self.status_text(r['status'])}",
        ]
        QMessageBox.information(self, "Fiche d'écrou — consultation", "\n".join(lines))

    def export_csv(self):
        if not self.records:
            QMessageBox.information(self, "Export", "Aucune donnée à exporter.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le registre", "registre_ecrou.csv", "CSV (*.csv)")
        if not path:
            return
        columns = [
            "register_number","family_name","other_names","given_names","admitted_at",
            "registered_at","admission_authority","title_reference","title_type",
            "issuing_authority","valid_until","local_file_reference",
            "paper_register_volume","paper_page","status"
        ]
        try:
            with Path(path).open("w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.DictWriter(stream, fieldnames=columns, delimiter=";", extrasaction="ignore")
                writer.writeheader()
                writer.writerows(self.records)
        except OSError as exc:
            QMessageBox.critical(self, "Export impossible", str(exc))
            return
        QMessageBox.information(self, "Export terminé", f"Fichier créé :\n{path}")
