from __future__ import annotations

from datetime import datetime, timezone

from PySide2.QtCore import QDate, Qt
from PySide2.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QHeaderView, QInputDialog
)

from app.database import open_database
from app.services.security import user_permissions
from app.services.title_workflow import create_detention_title, verify_detention_title


class TitleCreateDialog(QDialog):
    def __init__(self, database_path: str, actor_id: str, parent=None):
        super().__init__(parent)
        self.database_path, self.actor_id = database_path, actor_id
        self.setWindowTitle("Enregistrer un titre de détention")
        self.resize(700, 650)
        root = QVBoxLayout(self)
        heading = QLabel("Enregistrer un titre de détention")
        heading.setStyleSheet("font-size:25px;font-weight:800;color:#173b66;")
        root.addWidget(heading)
        form = QFormLayout()
        self.person = QComboBox()
        self.document = QComboBox()
        self.title_type = QComboBox()
        self.title_type.addItems([
            "Mandat d'arrêt provisoire", "Mandat d'arrêt", "Ordonnance de mise en détention",
            "Jugement", "Arrêt", "Autre acte judiciaire"
        ])
        self.reference = QLineEdit()
        self.authority = QLineEdit()
        self.office = QLineEdit()
        self.issued = QDateEdit(QDate.currentDate())
        self.received = QDateEdit(QDate.currentDate())
        self.valid_from = QDateEdit(QDate.currentDate())
        self.valid_until = QDateEdit(QDate.currentDate())
        for widget in (self.issued, self.received, self.valid_from, self.valid_until):
            widget.setCalendarPopup(True)
            widget.setDisplayFormat("dd/MM/yyyy")
        self.has_issued = QCheckBox("Date connue")
        self.has_valid_from = QCheckBox("Date connue")
        self.has_valid_until = QCheckBox("Date connue")
        self.has_issued.setChecked(False)
        self.has_valid_from.setChecked(False)
        self.has_valid_until.setChecked(False)
        self.issued.setEnabled(False)
        self.valid_from.setEnabled(False)
        self.valid_until.setEnabled(False)
        self.has_issued.toggled.connect(self.issued.setEnabled)
        self.has_valid_from.toggled.connect(self.valid_from.setEnabled)
        self.has_valid_until.toggled.connect(self.valid_until.setEnabled)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Motif de l'enregistrement")
        form.addRow("Personne détenue *", self.person)
        form.addRow("Document source vérifié *", self.document)
        form.addRow("Nature du titre *", self.title_type)
        form.addRow("Référence *", self.reference)
        form.addRow("Autorité émettrice *", self.authority)
        form.addRow("Office / juridiction", self.office)
        issued_row = QHBoxLayout()
        issued_row.addWidget(self.issued)
        issued_row.addWidget(self.has_issued)
        form.addRow("Date d'émission", issued_row)
        form.addRow("Date de réception *", self.received)
        from_row = QHBoxLayout()
        from_row.addWidget(self.valid_from)
        from_row.addWidget(self.has_valid_from)
        form.addRow("Début de validité", from_row)
        until_row = QHBoxLayout()
        until_row.addWidget(self.valid_until)
        until_row.addWidget(self.has_valid_until)
        form.addRow("Fin de validité", until_row)
        form.addRow("Motif *", self.reason)
        root.addLayout(form)
        actions = QHBoxLayout()
        save = QPushButton("Enregistrer le titre")
        cancel = QPushButton("Annuler")
        save.clicked.connect(self.save)
        cancel.clicked.connect(self.reject)
        actions.addStretch()
        actions.addWidget(save)
        actions.addWidget(cancel)
        root.addLayout(actions)
        self.person.currentIndexChanged.connect(self.load_documents)
        self.load_people()
        self.setStyleSheet("QDialog{background:#f4f6fa;font-family:'Segoe UI';} QLineEdit,QComboBox,QDateEdit{background:white;border:1px solid #ccd6e3;border-radius:6px;padding:7px;min-height:30px;} QPushButton{padding:9px 14px;}")

    def load_people(self):
        db = open_database(self.database_path)
        try:
            rows = db.execute("SELECT id,family_name,given_names,other_names FROM persons ORDER BY family_name,given_names").fetchall()
        finally:
            db.close()
        self.person.clear()
        for row in rows:
            name = " ".join(x for x in (row["family_name"], row["other_names"], row["given_names"]) if x)
            self.person.addItem(name, row["id"])
        self.load_documents()

    def load_documents(self):
        person_id = self.person.currentData()
        self.document.clear()
        if not person_id:
            return
        db = open_database(self.database_path)
        try:
            rows = db.execute(
                """SELECT id,original_filename FROM documents
                   WHERE owner_entity_type='person' AND owner_entity_id=?
                     AND verification_status='verified'
                   ORDER BY uploaded_at DESC""", (person_id,)
            ).fetchall()
        finally:
            db.close()
        for row in rows:
            self.document.addItem(row["original_filename"], row["id"])

    def save(self):
        if not all((self.person.currentData(), self.document.currentData(),
                    self.reference.text().strip(), self.authority.text().strip(),
                    self.reason.text().strip())):
            QMessageBox.warning(self, "Champs obligatoires", "Complétez la personne, le document vérifié, la référence, l'autorité et le motif.")
            return
        now = datetime.now(timezone.utc).isoformat()
        db = open_database(self.database_path)
        try:
            create_detention_title(
                db, actor_id=self.actor_id, person_id=self.person.currentData(),
                source_document_id=self.document.currentData(),
                title_type=self.title_type.currentText(), title_reference=self.reference.text(),
                issuing_authority=self.authority.text(), issuing_office=self.office.text() or None,
                issued_at=self.issued.date().toString("yyyy-MM-dd") if self.has_issued.isChecked() else None,
                received_at=self.received.date().toString("yyyy-MM-dd"),
                valid_from=self.valid_from.date().toString("yyyy-MM-dd") if self.has_valid_from.isChecked() else None,
                valid_until=self.valid_until.date().toString("yyyy-MM-dd") if self.has_valid_until.isChecked() else None,
                reason=self.reason.text(), now=now
            )
        except Exception as exc:
            QMessageBox.critical(self, "Enregistrement impossible", str(exc))
            return
        finally:
            db.close()
        self.accept()


class TitleManagementDialog(QDialog):
    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path, self.current_user = database_path, current_user
        self.setWindowTitle("PKANGBAYI | Titres de détention")
        self.resize(1250, 760)
        root = QVBoxLayout(self)
        heading = QLabel("Titres de détention")
        heading.setStyleSheet("font-size:30px;font-weight:800;color:#173b66;")
        intro = QLabel("Enregistrement et contrôle humain des titres. Aucun statut ne déclenche automatiquement une libération.")
        intro.setWordWrap(True)
        root.addWidget(heading)
        root.addWidget(intro)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["PERSONNE", "TYPE", "RÉFÉRENCE", "AUTORITÉ", "REÇU LE", "VALIDITÉ", "STATUT"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table, 1)
        actions = QHBoxLayout()
        self.add_button = QPushButton("＋ Enregistrer un titre")
        self.verify_button = QPushButton("Vérifier le titre sélectionné")
        close = QPushButton("Fermer")
        self.add_button.clicked.connect(self.add_title)
        self.verify_button.clicked.connect(self.verify_title)
        close.clicked.connect(self.accept)
        db = open_database(database_path)
        try:
            permissions = user_permissions(db, current_user["id"])
        finally:
            db.close()
        self.add_button.setEnabled("detention_title.register" in permissions)
        self.verify_button.setEnabled("detention_title.verify" in permissions)
        actions.addWidget(self.add_button)
        actions.addWidget(self.verify_button)
        actions.addStretch()
        actions.addWidget(close)
        root.addLayout(actions)
        self.refresh()
        self.setStyleSheet("QDialog{background:#f4f6fa;font-family:'Segoe UI';} QTableWidget{background:white;alternate-background-color:#f7f9fc;gridline-color:#e8edf3;} QHeaderView::section{background:#eaf0f7;padding:9px;font-weight:700;} QPushButton{padding:10px 14px;}")

    def refresh(self):
        db = open_database(self.database_path)
        try:
            from app.services.security import require_permissions
            require_permissions(db, self.current_user["id"], {"detention_title.view"})
            rows = db.execute(
                """SELECT t.id,p.family_name,p.given_names,t.title_type,t.title_reference,
                          t.issuing_authority,t.received_at,t.valid_until,t.title_status,t.created_by
                   FROM detention_titles t JOIN persons p ON p.id=t.person_id
                   ORDER BY t.received_at DESC"""
            ).fetchall()
        finally:
            db.close()
        self.rows = [dict(row) for row in rows]
        self.table.setRowCount(len(self.rows))
        for index, row in enumerate(self.rows):
            values = [
                " ".join(x for x in (row["family_name"], row["given_names"]) if x),
                row["title_type"], row["title_reference"], row["issuing_authority"],
                row["received_at"], row["valid_until"] or "Non précisée", row["title_status"]
            ]
            for column, value in enumerate(values):
                self.table.setItem(index, column, QTableWidgetItem(str(value or "—")))

    def add_title(self):
        dialog = TitleCreateDialog(self.database_path, self.current_user["id"], self)
        if dialog.exec_():
            self.refresh()

    def verify_title(self):
        index = self.table.currentRow()
        if index < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez un titre.")
            return
        title = self.rows[index]
        if title["created_by"] == self.current_user["id"]:
            QMessageBox.warning(self, "Séparation des tâches", "Le greffier qui a enregistré le titre ne peut pas vérifier son propre enregistrement.")
            return
        decision, ok = QInputDialog.getItem(
            self, "Vérification humaine", "Résultat du contrôle :",
            ["confirmed", "contested", "cancelled_by_act"], 0, False
        )
        if not ok:
            return
        labels = {"confirmed": "Confirmer après contrôle", "contested": "Contester",
                  "cancelled_by_act": "Annuler sur présentation d'un acte"}
        reason, ok = QInputDialog.getText(self, labels[decision], "Motif et référence du contrôle :")
        if not ok or not reason.strip():
            QMessageBox.warning(self, "Motif obligatoire", "Le contrôle doit être justifié.")
            return
        db = open_database(self.database_path)
        try:
            verify_detention_title(
                db, title_id=title["id"], actor_id=self.current_user["id"],
                decision=decision, reason=reason.strip(),
                now=datetime.now(timezone.utc).isoformat()
            )
        except Exception as exc:
            QMessageBox.critical(self, "Vérification impossible", str(exc))
            return
        finally:
            db.close()
        self.refresh()
