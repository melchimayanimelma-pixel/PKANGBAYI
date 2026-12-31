from __future__ import annotations

from datetime import datetime, timezone

from PySide2.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QHeaderView
)

from app.database import open_database
from app.database.connection import new_id
from app.services.security import require_permissions
from app.services.title_workflow import _audit


class FacilityEditDialog(QDialog):
    def __init__(self, row=None, parent=None):
        super().__init__(parent)
        self.row = row
        self.setWindowTitle("Établissement pénitentiaire")
        self.resize(620, 480)
        form = QFormLayout(self)
        self.name = QLineEdit()
        self.kind = QComboBox()
        self.kind.addItems(["prison centrale", "prison provinciale", "maison d'arrêt", "autre"])
        self.province, self.territory, self.commune, self.address = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.active = QCheckBox("Établissement actif")
        self.active.setChecked(True)
        if row:
            self.name.setText(row["official_name"])
            self.kind.setCurrentText(row["facility_type"])
            self.province.setText(row["province"] or "")
            self.territory.setText(row["territory"] or "")
            self.commune.setText(row["commune"] or "")
            self.address.setText(row["address"] or "")
            self.active.setChecked(bool(row["active"]))
        for label, widget in [
            ("Nom officiel *", self.name), ("Type *", self.kind), ("Province", self.province),
            ("Territoire", self.territory), ("Ville / commune", self.commune),
            ("Adresse", self.address), ("", self.active)
        ]:
            form.addRow(label, widget)
        buttons = QHBoxLayout()
        save, cancel = QPushButton("Enregistrer"), QPushButton("Annuler")
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)


class FacilitySettingsDialog(QDialog):
    """Manage facility identity while retaining historical references."""

    def __init__(self, database_path: str, actor_id: str, parent=None):
        super().__init__(parent)
        self.database_path, self.actor_id = database_path, actor_id
        self.setWindowTitle("PKANGBAYI | Paramètres de l'établissement")
        self.resize(1050, 700)
        root = QVBoxLayout(self)
        title = QLabel("Paramètres de l'établissement")
        title.setStyleSheet("font-size:28px;font-weight:800;color:#173b66;")
        root.addWidget(title)
        note = QLabel("Les établissements ayant des dossiers historiques ne peuvent pas être supprimés. Leur désactivation conserve toutes les références.")
        note.setWordWrap(True)
        root.addWidget(note)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["NOM OFFICIEL", "TYPE", "PROVINCE", "TERRITOIRE", "COMMUNE", "ÉTAT"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        root.addWidget(self.table, 1)
        actions = QHBoxLayout()
        add, edit, close = QPushButton("＋ Ajouter"), QPushButton("Modifier"), QPushButton("Fermer")
        add.clicked.connect(self.add_facility)
        edit.clicked.connect(self.edit_facility)
        close.clicked.connect(self.accept)
        actions.addWidget(add)
        actions.addWidget(edit)
        actions.addStretch()
        actions.addWidget(close)
        root.addLayout(actions)
        self.refresh()

    def refresh(self):
        db = open_database(self.database_path)
        try:
            require_permissions(db, self.actor_id, {"settings.manage"})
            rows = db.execute("SELECT * FROM facilities ORDER BY active DESC, official_name").fetchall()
        finally:
            db.close()
        self.rows = [dict(row) for row in rows]
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            values = [row["official_name"], row["facility_type"], row["province"],
                      row["territory"], row["commune"], "Actif" if row["active"] else "Inactif"]
            for j, value in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(str(value or "—")))

    def save(self, dialog, existing=None):
        if not dialog.name.text().strip():
            QMessageBox.warning(self, "Nom requis", "Le nom officiel est obligatoire.")
            return
        db = open_database(self.database_path)
        now = datetime.now(timezone.utc).isoformat()
        try:
            require_permissions(db, self.actor_id, {"settings.manage"})
            db.execute("BEGIN IMMEDIATE")
            if existing:
                if not dialog.active.isChecked():
                    used = db.execute("SELECT 1 FROM penal_files WHERE facility_id=? LIMIT 1", (existing["id"],)).fetchone()
                    count = db.execute("SELECT COUNT(*) FROM facilities WHERE active=1").fetchone()[0]
                    if used and count <= 1:
                        raise ValueError("Impossible de désactiver le seul établissement actif contenant des dossiers.")
                db.execute(
                    """UPDATE facilities SET official_name=?,facility_type=?,province=?,territory=?,
                       commune=?,address=?,active=? WHERE id=?""",
                    (dialog.name.text().strip(), dialog.kind.currentText(),
                     dialog.province.text().strip() or None, dialog.territory.text().strip() or None,
                     dialog.commune.text().strip() or None, dialog.address.text().strip() or None,
                     int(dialog.active.isChecked()), existing["id"])
                )
                _audit(db, self.actor_id, "facility.update", "facility", existing["id"],
                       "Modification de l'identité de l'établissement", None, now)
            else:
                facility_id = new_id()
                db.execute(
                    """INSERT INTO facilities(id,official_name,facility_type,province,territory,
                       commune,address,created_at,active) VALUES(?,?,?,?,?,?,?,?,?)""",
                    (facility_id, dialog.name.text().strip(), dialog.kind.currentText(),
                     dialog.province.text().strip() or None, dialog.territory.text().strip() or None,
                     dialog.commune.text().strip() or None, dialog.address.text().strip() or None,
                     now, int(dialog.active.isChecked()))
                )
                _audit(db, self.actor_id, "facility.create", "facility", facility_id,
                       "Création de l'identité de l'établissement", None, now)
            db.commit()
        except Exception as exc:
            db.rollback()
            QMessageBox.critical(self, "Enregistrement impossible", str(exc))
            return
        finally:
            db.close()
        self.refresh()

    def add_facility(self):
        dialog = FacilityEditDialog(parent=self)
        if dialog.exec_():
            self.save(dialog)

    def edit_facility(self):
        index = self.table.currentRow()
        if index < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez un établissement.")
            return
        dialog = FacilityEditDialog(self.rows[index], self)
        if dialog.exec_():
            self.save(dialog, self.rows[index])
