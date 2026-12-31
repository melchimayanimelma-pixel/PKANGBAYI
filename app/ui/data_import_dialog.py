from __future__ import annotations

from pathlib import Path

from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QHeaderView
)

from app.database import open_database
from app.services.data_import import (
    DataImportError, import_person_rows, list_access_tables, list_excel_sheets,
    read_source, suggest_mapping, validate_person_rows,
)


FIELD_LABELS = [
    ("family_name", "Nom *"),
    ("given_names", "Prénom(s)"),
    ("other_names", "Postnom"),
    ("aliases", "Alias / surnoms"),
    ("date_of_birth", "Date de naissance"),
    ("place_of_birth", "Lieu de naissance"),
    ("sex_as_recorded", "Sexe tel que consigné"),
    ("nationality", "Nationalité"),
    ("occupation", "Profession"),
    ("usual_residence", "Résidence"),
    ("origin_commune", "Commune d’origine"),
    ("file_reference", "Référence du dossier"),
    ("opened_at", "Date d'ouverture du dossier *"),
]


class DataImportDialog(QDialog):
    """Assistant de prévisualisation et importation des fiches historiques."""

    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.current_user = current_user
        self.source_headers = []
        self.source_rows = []
        self.validated_rows = []
        self.setWindowTitle("PKANGBAYI | Importation Excel et Access")
        self.resize(1180, 820)
        self.setMinimumSize(900, 650)

        root = QVBoxLayout(self)
        title = QLabel("Importer des données historiques")
        title.setStyleSheet("font-size:28px;font-weight:800;color:#173b66;")
        subtitle = QLabel(
            "Importez des fiches individuelles depuis Excel, CSV ou Access. "
            "Les fichiers sources restent inchangés. L'importation ne valide aucun titre judiciaire."
        )
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        file_row = QHBoxLayout()
        self.path = QLineEdit()
        self.path.setReadOnly(True)
        self.path.setPlaceholderText("Sélectionnez un fichier .xlsx, .xls, .csv, .mdb ou .accdb")
        browse = QPushButton("Choisir un fichier")
        browse.clicked.connect(self.choose_file)
        file_row.addWidget(self.path, 1)
        file_row.addWidget(browse)
        root.addLayout(file_row)

        selection = QHBoxLayout()
        selection.addWidget(QLabel("Feuille / table :"))
        self.source_object = QComboBox()
        self.source_object.setMinimumWidth(260)
        selection.addWidget(self.source_object)
        preview = QPushButton("Lire et prévisualiser")
        preview.clicked.connect(self.load_preview)
        selection.addWidget(preview)
        selection.addStretch()
        root.addLayout(selection)

        self.preview_table = QTableWidget(0, 0)
        self.preview_table.setAlternatingRowColors(True)
        self.preview_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.preview_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.preview_table.verticalHeader().setVisible(False)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        root.addWidget(self.preview_table, 2)

        mapping_title = QLabel("Correspondance des colonnes")
        mapping_title.setStyleSheet("font-size:18px;font-weight:700;color:#263b56;")
        root.addWidget(mapping_title)
        self.mapping_table = QTableWidget(len(FIELD_LABELS), 2)
        self.mapping_table.setHorizontalHeaderLabels(["Champ PKANGBAYI", "Colonne du fichier source"])
        self.mapping_table.verticalHeader().setVisible(False)
        self.mapping_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.mapping_table.setMaximumHeight(300)
        root.addWidget(self.mapping_table, 1)

        form = QFormLayout()
        self.facility = QComboBox()
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Motif de migration des données historiques")
        form.addRow("Établissement de destination *", self.facility)
        form.addRow("Motif de l'importation *", self.reason)
        root.addLayout(form)
        self.load_facilities()

        actions = QHBoxLayout()
        self.status = QLabel("Aucun fichier chargé.")
        self.status.setWordWrap(True)
        actions.addWidget(self.status, 1)
        self.import_button = QPushButton("Confirmer l'importation")
        self.import_button.setEnabled(False)
        self.import_button.clicked.connect(self.confirm_import)
        close = QPushButton("Fermer")
        close.clicked.connect(self.reject)
        actions.addWidget(self.import_button)
        actions.addWidget(close)
        root.addLayout(actions)
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;color:#17243a;font-family:'Segoe UI';}
            QLineEdit,QComboBox{background:white;border:1px solid #ccd6e3;border-radius:6px;padding:8px;min-height:30px;font-size:14px;}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:9px 14px;min-height:34px;font-weight:600;}
            QPushButton:disabled{color:#8794a5;background:#edf0f4;}
            QTableWidget{background:white;alternate-background-color:#f7f9fc;gridline-color:#e8edf3;}
            QHeaderView::section{background:#eaf0f7;color:#263b56;padding:8px;border:none;font-weight:700;}
        """)

    def load_facilities(self):
        db = open_database(self.database_path)
        try:
            rows = db.execute(
                "SELECT id, official_name FROM facilities WHERE active=1 ORDER BY official_name"
            ).fetchall()
        finally:
            db.close()
        self.facility.clear()
        for row in rows:
            self.facility.addItem(row["official_name"], row["id"])

    def choose_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Choisir la source", "",
            "Fichiers compatibles (*.xlsx *.xls *.csv *.mdb *.accdb);;Tous les fichiers (*)"
        )
        if not filename:
            return
        self.path.setText(filename)
        self.source_object.clear()
        self.source_headers, self.source_rows, self.validated_rows = [], [], []
        self.import_button.setEnabled(False)
        suffix = Path(filename).suffix.lower()
        try:
            if suffix in {".xlsx", ".xls"}:
                choices = list_excel_sheets(filename)
            elif suffix in {".mdb", ".accdb"}:
                choices = list_access_tables(filename)
            else:
                choices = []
            for item in choices:
                self.source_object.addItem(item)
            self.status.setText(
                f"{len(choices)} feuille(s) ou table(s) détectée(s)." if choices
                else "Fichier sélectionné. Cliquez sur « Lire et prévisualiser »."
            )
        except Exception as exc:
            QMessageBox.warning(self, "Lecture de la source impossible", str(exc))

    def load_preview(self):
        filename = self.path.text().strip()
        if not filename:
            QMessageBox.warning(self, "Source requise", "Choisissez d'abord un fichier.")
            return
        suffix = Path(filename).suffix.lower()
        selected = self.source_object.currentText() or None
        try:
            self.source_headers, self.source_rows = read_source(
                filename,
                sheet_name=selected if suffix in {".xlsx", ".xls"} else None,
                table_name=selected if suffix in {".mdb", ".accdb"} else None,
            )
            self._populate_preview()
            self._populate_mapping()
            self._validate()
        except Exception as exc:
            self.import_button.setEnabled(False)
            QMessageBox.critical(self, "Prévisualisation impossible", str(exc))

    def _populate_preview(self):
        headers = self.source_headers[:12]
        self.preview_table.setColumnCount(len(headers))
        self.preview_table.setHorizontalHeaderLabels(headers)
        rows = self.source_rows[:12]
        self.preview_table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for col_index, header in enumerate(headers):
                value = row.get(header)
                item = QTableWidgetItem("" if value is None else str(value))
                self.preview_table.setItem(row_index, col_index, item)

    def _populate_mapping(self):
        suggested = suggest_mapping(self.source_headers)
        self.mapping_table.setRowCount(len(FIELD_LABELS))
        for row, (field, label) in enumerate(FIELD_LABELS):
            self.mapping_table.setItem(row, 0, QTableWidgetItem(label))
            combo = QComboBox()
            combo.addItem("— Ne pas importer —", "")
            for header in self.source_headers:
                combo.addItem(header, header)
            if field in suggested:
                index = combo.findData(suggested[field])
                if index >= 0:
                    combo.setCurrentIndex(index)
            combo.currentIndexChanged.connect(self._validate)
            self.mapping_table.setCellWidget(row, 1, combo)

    def _mapping(self):
        result = {}
        for row, (field, _label) in enumerate(FIELD_LABELS):
            combo = self.mapping_table.cellWidget(row, 1)
            if combo and combo.currentData():
                result[field] = combo.currentData()
        return result

    def _validate(self, *_args):
        if not self.source_rows:
            self.import_button.setEnabled(False)
            return
        try:
            mapping = self._mapping()
            if "opened_at" not in mapping:
                raise DataImportError("Associez une colonne à « Date d'ouverture du dossier ».")
            self.validated_rows = validate_person_rows(self.source_rows, mapping)
            invalid = [row for row in self.validated_rows if row["_errors"]]
            self.import_button.setEnabled(
                bool(self.facility.currentData()) and not invalid and "family_name" in mapping
            )
            self.status.setText(
                f"{len(self.validated_rows)} ligne(s) prêtes. "
                f"{len(invalid)} ligne(s) avec erreur(s). "
                "Les lignes invalides doivent être corrigées dans la source avant import."
            )
        except Exception as exc:
            self.import_button.setEnabled(False)
            self.status.setText(str(exc))

    def confirm_import(self):
        self._validate()
        if not self.import_button.isEnabled():
            QMessageBox.warning(self, "Importation non prête", self.status.text())
            return
        if not self.reason.text().strip():
            QMessageBox.warning(self, "Motif obligatoire", "Saisissez le motif de l'importation.")
            return
        answer = QMessageBox.question(
            self, "Confirmer l'importation",
            f"Importer {len(self.validated_rows)} fiche(s) dans {self.facility.currentText()} ?\n\n"
            "Les personnes déjà présentes seront ignorées comme doublons exacts. "
            "Aucun titre de détention ni écrou ne sera créé automatiquement.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        db = open_database(self.database_path)
        try:
            result = import_person_rows(
                db, facility_id=self.facility.currentData(),
                actor_id=self.current_user["id"], reason=self.reason.text().strip(),
                source_name=self.path.text(), rows=self.validated_rows
            )
        except Exception as exc:
            QMessageBox.critical(self, "Importation annulée", str(exc))
            return
        finally:
            db.close()
        QMessageBox.information(
            self, "Importation terminée",
            f"Lignes examinées : {result['examined']}\n"
            f"Fiches importées : {result['imported']}\n"
            f"Doublons ignorés : {result['duplicates']}\n"
            f"Référence de l'opération : {result['batch_id']}"
        )
        self.accept()
