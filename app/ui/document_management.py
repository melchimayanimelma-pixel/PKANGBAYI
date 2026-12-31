from __future__ import annotations

import mimetypes
from datetime import datetime, timezone
from pathlib import Path

from PySide2.QtCore import QDate, QUrl
from PySide2.QtGui import QDesktopServices
from PySide2.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QHeaderView, QInputDialog, QCheckBox
)

from app.database import open_database
from app.services.secure_document_storage import SecureDocumentStorage
from app.services.title_workflow import verify_document
from app.services.security import user_permissions, is_medical_document_category


class DocumentManagementDialog(QDialog):
    """Register, consult/export and independently verify encrypted file records."""

    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path = Path(database_path)
        self.storage_root = self.database_path.parent / "pkangbayi_documents"
        self.current_user = current_user
        self.actor_id = current_user["id"]
        self.setWindowTitle("PKANGBAYI | Documents du greffe")
        self.resize(1280, 790)
        self.setMinimumSize(980, 650)
        root = QVBoxLayout(self)
        heading = QLabel("Documents du greffe")
        heading.setStyleSheet("font-size:28px;font-weight:800;color:#173b66;")
        intro = QLabel("Les pièces sont chiffrées au repos. L'export crée une copie lisible à l'emplacement choisi et chaque consultation est tracée.")
        intro.setWordWrap(True)
        root.addWidget(heading)
        root.addWidget(intro)

        form = QFormLayout()
        self.person = QComboBox()
        self.category = QComboBox()
        self.category.setEditable(False)
        self.category.addItems(["Titre de détention", "Décision judiciaire", "Pièce d'identité", "Procès-verbal", "Correspondance", "Document médical / santé", "Autre pièce"])
        self.received = QDateEdit(QDate.currentDate())
        self.received.setCalendarPopup(True)
        self.received.setDisplayFormat("dd/MM/yyyy")
        self.document_date = QDateEdit(QDate(1900, 1, 1))
        self.document_date.setCalendarPopup(True)
        self.document_date.setDisplayFormat("dd/MM/yyyy")
        self.document_date.setSpecialValueText("Date non précisée")
        self.document_date.setMinimumDate(QDate(1900, 1, 1))
        self.filename = QLineEdit()
        self.filename.setReadOnly(True)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Motif obligatoire de l'enregistrement")
        self.medical_confidential = QCheckBox("Confidentiel médical / santé")
        self.medical_confidential.setToolTip("Accès réservé aux comptes disposant des permissions médicales.")
        choose = QPushButton("Choisir une pièce…")
        choose.clicked.connect(self.choose_file)
        file_row = QHBoxLayout()
        file_row.addWidget(self.filename, 1)
        file_row.addWidget(choose)
        form.addRow("Dossier individuel *", self.person)
        form.addRow("Catégorie *", self.category)
        form.addRow("Fichier *", file_row)
        form.addRow("Date de réception *", self.received)
        form.addRow("Date portée sur la pièce", self.document_date)
        form.addRow("Motif *", self.reason)
        form.addRow("Confidentialité", self.medical_confidential)
        root.addLayout(form)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["CATÉGORIE", "NOM ORIGINAL", "REÇU LE", "PERSONNE", "VÉRIFICATION", "ID PERSONNE", "ID DOCUMENT"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table, 1)

        actions = QHBoxLayout()
        self.register_button = QPushButton("Enregistrer la pièce chiffrée")
        self.export_button = QPushButton("Consulter / exporter la pièce sélectionnée")
        self.verify_button = QPushButton("Vérifier la pièce sélectionnée")
        close = QPushButton("Fermer")
        self.register_button.clicked.connect(self.register_document)
        self.export_button.clicked.connect(self.export_document)
        self.verify_button.clicked.connect(self.review_document)
        close.clicked.connect(self.accept)
        actions.addWidget(self.register_button)
        actions.addWidget(self.export_button)
        actions.addWidget(self.verify_button)
        actions.addStretch()
        actions.addWidget(close)
        root.addLayout(actions)

        db = open_database(self.database_path)
        try:
            permissions = user_permissions(db, self.actor_id)
            people = []
            if "document.register" in permissions:
                people = db.execute(
                    """SELECT p.id, p.family_name, p.given_names, pf.local_file_reference
                       FROM persons p JOIN penal_files pf ON pf.person_id=p.id
                       ORDER BY p.family_name, p.given_names, pf.opened_at DESC"""
                ).fetchall()
        finally:
            db.close()
        self.person.addItem("— Sélectionner un dossier —", None)
        for row in people:
            label = " ".join(x for x in (row["family_name"], row["given_names"]) if x)
            self.person.addItem(f"{label} · {row['local_file_reference']}", row["id"])
        self.can_register = "document.register" in permissions
        self.can_view = "document.view" in permissions
        self.can_verify = "document.verify" in permissions
        self.can_medical_register = "document.medical.register" in permissions
        self.can_medical_view = "document.medical.view" in permissions or "document.medical.verify" in permissions
        self.medical_confidential.setEnabled(self.can_medical_register)
        self.register_button.setEnabled(self.can_register)
        self.export_button.setEnabled(self.can_view)
        self.verify_button.setEnabled(self.can_verify)
        self.refresh()
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;color:#17243a;font-family:'Segoe UI';}
            QLineEdit,QComboBox,QDateEdit{background:white;border:1px solid #ccd6e3;border-radius:6px;padding:7px;min-height:30px;}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:9px 13px;min-height:34px;font-weight:600;}
            QPushButton:disabled{color:#8794a5;background:#edf0f4;}
            QTableWidget{background:white;alternate-background-color:#f7f9fc;gridline-color:#e8edf3;}
            QHeaderView::section{background:#eaf0f7;color:#263b56;padding:8px;border:none;font-weight:700;}
        """)

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une pièce à enregistrer")
        if path:
            self.filename.setText(path)

    def refresh(self):
        db = open_database(self.database_path)
        try:
            permissions = user_permissions(db, self.actor_id)
            if permissions.intersection({"document.view", "document.verify"}):
                rows = db.execute(
                    """SELECT d.id,d.document_category,d.original_filename,d.received_at,
                              d.verification_status,d.owner_entity_id,p.family_name,p.given_names,d.medical_confidential
                       FROM documents d LEFT JOIN persons p
                         ON d.owner_entity_type='person' AND p.id=d.owner_entity_id
                       ORDER BY d.uploaded_at DESC"""
                ).fetchall()
            else:
                rows = []
            self.can_register = "document.register" in permissions
            self.can_view = "document.view" in permissions
            self.can_verify = "document.verify" in permissions
            self.can_medical_register = "document.medical.register" in permissions
            self.can_medical_view = "document.medical.view" in permissions or "document.medical.verify" in permissions
            self.medical_confidential.setEnabled(self.can_medical_register)
            rows = [row for row in rows if self.can_medical_view or not (bool(row["medical_confidential"]) or is_medical_document_category(row["document_category"]))]
        finally:
            db.close()
        self.register_button.setEnabled(self.can_register)
        self.export_button.setEnabled(self.can_view)
        self.verify_button.setEnabled(self.can_verify)
        self.rows = [dict(row) for row in rows]
        self.table.setRowCount(len(self.rows))
        for index, row in enumerate(self.rows):
            person = " ".join(x for x in (row["family_name"], row["given_names"]) if x)
            values = [row["document_category"], row["original_filename"], row["received_at"], person, row["verification_status"], row["owner_entity_id"], row["id"]]
            for column, value in enumerate(values):
                self.table.setItem(index, column, QTableWidgetItem(str(value or "—")))
        self.table.setColumnHidden(5, True)
        self.table.setColumnHidden(6, True)

    def _selected(self):
        index = self.table.currentRow()
        if index < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez une pièce dans la liste.")
            return None
        return self.rows[index]

    def register_document(self):
        source = self.filename.text().strip()
        person_id = self.person.currentData()
        reason = self.reason.text().strip()
        if not source or not person_id or not self.category.currentText().strip() or not reason:
            QMessageBox.warning(self, "Champs obligatoires", "Sélectionnez un dossier, une pièce, une catégorie et indiquez le motif.")
            return
        if is_medical_document_category(self.category.currentText()) and not self.can_medical_register:
            QMessageBox.warning(self, "Accès médical restreint", "Seul un compte du greffier principal disposant de la permission médicale peut enregistrer cette catégorie.")
            return
        path = Path(source)
        try:
            if not path.is_file() or path.is_symlink():
                raise ValueError("Le fichier sélectionné est introuvable ou non sûr.")
            content = path.read_bytes()
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            document_date = None if self.document_date.date() == QDate(1900, 1, 1) else self.document_date.date().toString("yyyy-MM-dd")
            db = open_database(self.database_path)
            try:
                SecureDocumentStorage(self.storage_root).store(
                    db, actor_id=self.actor_id, person_id=person_id,
                    category=self.category.currentText().strip(), original_filename=path.name,
                    content=content, mime_type=mime,
                    received_at=self.received.date().toString("yyyy-MM-dd"),
                    document_date=document_date, reason=reason,
                    now=datetime.now(timezone.utc).isoformat(),
                    medical_confidential=self.medical_confidential.isChecked()
                )
            finally:
                db.close()
        except Exception as exc:
            QMessageBox.critical(self, "Enregistrement impossible", str(exc))
            return
        self.filename.clear()
        self.reason.clear()
        self.medical_confidential.setChecked(False)
        self.refresh()
        QMessageBox.information(self, "Pièce enregistrée", "La pièce a été chiffrée et ajoutée au dossier individuel.")

    def export_document(self):
        row = self._selected()
        if row is None:
            return
        destination, _ = QFileDialog.getSaveFileName(self, "Exporter une copie lisible", row["original_filename"], "Tous les fichiers (*)")
        if not destination:
            return
        try:
            db = open_database(self.database_path)
            try:
                _name, _mime, content = SecureDocumentStorage(self.storage_root).open(db, actor_id=self.actor_id, document_id=row["id"])
            finally:
                db.close()
            target = Path(destination)
            with target.open("xb") as stream:
                stream.write(content)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(target))):
                QMessageBox.information(self, "Export terminé", f"Copie exportée : {target}\nOuvrez-la avec un logiciel compatible.")
        except FileExistsError:
            QMessageBox.warning(self, "Fichier existant", "Choisissez un nouveau nom ou un autre emplacement pour éviter d'écraser un fichier.")
        except Exception as exc:
            QMessageBox.critical(self, "Consultation impossible", str(exc))

    def review_document(self):
        row = self._selected()
        if row is None:
            return
        if row["verification_status"] != "unverified":
            QMessageBox.information(self, "Vérification", "Cette pièce a déjà fait l'objet d'une décision de vérification.")
            return
        decision, ok = QInputDialog.getItem(self, "Vérification humaine", "Résultat du contrôle visuel :", ["verified", "rejected"], 0, False)
        if not ok:
            return
        reason, ok = QInputDialog.getText(self, "Motif de vérification", "Motif et référence du contrôle :")
        if not ok or not reason.strip():
            QMessageBox.warning(self, "Motif obligatoire", "Le contrôle doit être justifié.")
            return
        db = open_database(self.database_path)
        try:
            verify_document(db, document_id=row["id"], actor_id=self.actor_id, decision=decision,
                            reason=reason.strip(), now=datetime.now(timezone.utc).isoformat())
        except Exception as exc:
            QMessageBox.critical(self, "Vérification impossible", str(exc))
            return
        finally:
            db.close()
        self.refresh()
