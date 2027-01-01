from __future__ import annotations

from datetime import datetime
from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QComboBox, QDateTimeEdit, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QHeaderView
)

from app.database import open_database
from app.services.greffe_operations import (
    GreffeOperationError, list_operations, register_operation,
)


class OperationEntryDialog(QDialog):
    def __init__(self, database_path: str, actor_id: str, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.actor_id = actor_id
        self.setWindowTitle("PKANGBAYI | Nouvelle opération du greffe")
        self.resize(760, 650)
        root = QVBoxLayout(self)
        title = QLabel("Enregistrer une opération")
        title.setStyleSheet("font-size:26px;font-weight:800;color:#173b66;")
        root.addWidget(title)
        note = QLabel(
            "Saisissez les faits et les références figurant dans les pièces disponibles. "
            "Cet enregistrement ne modifie ni le statut de détention, ni le titre, ni la décision d'une autorité."
        )
        note.setWordWrap(True)
        note.setStyleSheet("background:#edf4fc;color:#294b70;padding:12px;border-radius:7px;")
        root.addWidget(note)

        form = QFormLayout()
        self.kind = QComboBox()
        self.kind.addItem("Mouvement / transfert", "transfer")
        self.kind.addItem("Incident", "incident")
        self.kind.addItem("Classement / archive", "archive")
        self.file = QComboBox()
        self.occurred = QLineEdit(datetime.now().astimezone().isoformat(timespec="seconds"))
        self.reference = QLineEdit()
        self.origin = QLineEdit()
        self.destination = QLineEdit()
        self.details = QTextEdit()
        self.details.setMinimumHeight(120)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Pourquoi cette inscription est-elle effectuée ?")
        self.file.setMinimumContentsLength(35)

        db = open_database(database_path)
        try:
            rows = db.execute(
                """SELECT pf.id, pf.local_file_reference, p.family_name,
                          p.given_names, f.official_name
                   FROM penal_files pf
                   JOIN persons p ON p.id=pf.person_id
                   JOIN facilities f ON f.id=pf.facility_id
                   ORDER BY p.family_name, p.given_names"""
            ).fetchall()
            for row in rows:
                label = f"{row['local_file_reference']} — {row['family_name']} {row['given_names']} ({row['official_name']})"
                self.file.addItem(label, row["id"])
        finally:
            db.close()

        form.addRow("Type d'opération *", self.kind)
        form.addRow("Dossier individuel *", self.file)
        form.addRow("Date/heure ISO 8601 avec fuseau *", self.occurred)
        form.addRow("Référence de l'acte / registre", self.reference)
        form.addRow("Origine / lieu de départ", self.origin)
        form.addRow("Destination / emplacement d'archive", self.destination)
        form.addRow("Description factuelle *", self.details)
        form.addRow("Motif de traçabilité *", self.reason)
        root.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)
        self.kind.currentIndexChanged.connect(self._update_fields)
        self._update_fields()
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;color:#17243a;font-family:'Segoe UI';}
            QLabel{font-size:15px;}
            QLineEdit,QComboBox,QTextEdit{background:white;border:1px solid #ccd6e3;border-radius:6px;padding:9px;font-size:15px;min-height:34px;}
            QPushButton{background:#245da8;color:white;border:0;border-radius:7px;padding:10px 18px;min-height:38px;font-weight:700;}
        """)

    def _update_fields(self, *_):
        kind = self.kind.currentData()
        self.origin.setEnabled(kind == "transfer")
        self.destination.setEnabled(kind in {"transfer", "archive"})
        self.reference.setPlaceholderText(
            "Référence de l'acte de transfert" if kind == "transfer"
            else "Référence du registre ou de la pièce" if kind == "incident"
            else "Cote ou référence d'archive"
        )

    def save(self):
        if self.file.currentData() is None:
            QMessageBox.warning(self, "Dossier requis", "Aucun dossier individuel n'est disponible.")
            return
        db = open_database(self.database_path)
        try:
            register_operation(
                db, actor_id=self.actor_id, operation_type=self.kind.currentData(),
                penal_file_id=self.file.currentData(), occurred_at=self.occurred.text().strip(),
                reference=self.reference.text(), origin=self.origin.text(),
                destination=self.destination.text(), details=self.details.toPlainText(),
                reason=self.reason.text(),
            )
        except (GreffeOperationError, ValueError) as exc:
            QMessageBox.warning(self, "Enregistrement impossible", str(exc))
            return
        except Exception as exc:
            QMessageBox.critical(self, "Erreur", f"L'opération n'a pas été enregistrée : {exc}")
            return
        finally:
            db.close()
        QMessageBox.information(self, "Enregistrement effectué", "L'opération a été enregistrée et ajoutée au journal de traçabilité.")
        self.accept()


class GreffeOperationsDialog(QDialog):
    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.current_user = current_user
        self.setWindowTitle("PKANGBAYI | Mouvements, incidents et archives")
        self.resize(1440, 820)
        root = QVBoxLayout(self)
        title = QLabel("Mouvements, incidents et archives")
        title.setStyleSheet("font-size:30px;font-weight:800;color:#173b66;")
        root.addWidget(title)
        note = QLabel(
            "Registre factuel et traçable du greffe. Les transferts sont consignés sans changer automatiquement "
            "l'établissement ou la situation juridique. Les archives sont des références de classement, sans suppression."
        )
        note.setWordWrap(True)
        note.setStyleSheet("font-size:15px;color:#52647d;")
        root.addWidget(note)

        toolbar = QHBoxLayout()
        self.filter = QComboBox()
        self.filter.addItem("Toutes les opérations", None)
        self.filter.addItem("Mouvements / transferts", "transfer")
        self.filter.addItem("Incidents", "incident")
        self.filter.addItem("Classements / archives", "archive")
        self.filter.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(self.filter)
        toolbar.addStretch()
        add = QPushButton("＋  Enregistrer une opération")
        add.clicked.connect(self.add_operation)
        toolbar.addWidget(add)
        root.addLayout(toolbar)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "TYPE", "DATE / HEURE", "DOSSIER", "PERSONNE",
            "RÉFÉRENCE", "ORIGINE", "DESTINATION", "DESCRIPTION", "ENREGISTRÉ PAR"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        root.addWidget(self.table, 1)
        footer = QHBoxLayout()
        self.count = QLabel("")
        footer.addWidget(self.count)
        footer.addStretch()
        close = QPushButton("Fermer")
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;color:#17243a;font-family:'Segoe UI';}
            QTableWidget{background:white;alternate-background-color:#f7f9fc;border:1px solid #dfe6ef;font-size:15px;gridline-color:#e8edf3;}
            QHeaderView::section{background:#eaf0f7;color:#263b56;padding:12px;border:none;font-size:13px;font-weight:700;}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:10px 16px;min-height:38px;font-size:15px;font-weight:600;}
            QPushButton:hover{background:#eaf1fb;}
        """)
        self.refresh()

    def refresh(self, *_):
        db = open_database(self.database_path)
        try:
            rows = list_operations(
                db, actor_id=self.current_user.get("id", ""),
                operation_type=self.filter.currentData(),
            )
        except Exception as exc:
            QMessageBox.warning(self, "Consultation impossible", str(exc))
            rows = []
        finally:
            db.close()
        labels = {"transfer": "Mouvement / transfert", "incident": "Incident", "archive": "Classement / archive"}
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [
                labels.get(row["operation_type"], row["operation_type"]),
                row["occurred_at"], row["local_file_reference"],
                f"{row['family_name']} {row['given_names']}".strip(),
                row["reference"], row["origin"], row["destination"],
                row["details"], row["recorded_by_name"],
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value or "—"))
                item.setToolTip(str(value or ""))
                self.table.setItem(index, column, item)
        self.count.setText(f"{len(rows)} opération(s) affichée(s).")

    def add_operation(self):
        dialog = OperationEntryDialog(
            self.database_path, self.current_user.get("id", ""), self
        )
        if dialog.exec_():
            self.refresh()


def open_greffe_operations(database_path: str, current_user: dict, parent=None):
    GreffeOperationsDialog(database_path, current_user, parent).exec_()
