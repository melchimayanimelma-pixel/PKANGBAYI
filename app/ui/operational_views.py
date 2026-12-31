from __future__ import annotations

from datetime import date, timedelta
from PySide2.QtCore import Qt
from PySide2.QtGui import QKeySequence
from PySide2.QtWidgets import QShortcut
from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QScrollArea, QFrame, QApplication,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox
)
from app.database import open_database


class DataListDialog(QDialog):
    def __init__(self, database_path: str, title: str, subtitle: str, headers: list[str], rows: list[tuple], parent=None):
        super().__init__(parent)
        self.setWindowTitle("PKANGBAYI | " + title)
        self.resize(1420, 850)
        self.setMinimumSize(1100, 680)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        heading = QLabel(title)
        heading.setStyleSheet("font-size:34px;font-weight:800;color:#173b66;")
        description = QLabel(subtitle)
        description.setStyleSheet("font-size:18px;color:#52647d;")
        layout.addWidget(heading)
        layout.addWidget(description)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher dans les résultats...")
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.table = QTableWidget(0, len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setAlternatingRowColors(True)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.table.setAutoScroll(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(48)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        footer = QHBoxLayout()
        self.count = QLabel("")
        self.count.setStyleSheet("font-size:17px;color:#52647d;")
        footer.addWidget(self.count)
        footer.addStretch()
        close = QPushButton("Fermer")
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        layout.addLayout(footer)
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;font-family:'Segoe UI';}
            QLineEdit{background:white;border:1px solid #ccd6e3;border-radius:7px;padding:12px;min-height:42px;font-size:18px;}
            QTableWidget{background:white;alternate-background-color:#f7f9fc;border:1px solid #dfe6ef;border-radius:8px;gridline-color:#e8edf3;font-size:18px;}
            QHeaderView::section{background:#eaf0f7;color:#263b56;padding:13px;border:none;font-size:17px;font-weight:700;}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:10px 18px;min-height:42px;font-size:18px;font-weight:600;}
        """)
        self._all_rows = [tuple("" if v is None else str(v) for v in row) for row in rows]
        self.search.textChanged.connect(self._populate)
        self.search_shortcut=QShortcut(QKeySequence.Find,self); self.search_shortcut.activated.connect(self.search.setFocus)
        self.copy_shortcut=QShortcut(QKeySequence.Copy,self); self.copy_shortcut.activated.connect(self.copy_selection)
        self._populate()

    def copy_selection(self):
        ranges=self.table.selectedRanges()
        if not ranges: return
        selected=ranges[0]
        lines=[]
        for row in range(selected.topRow(),selected.bottomRow()+1):
            lines.append("\\t".join((self.table.item(row,col).text() if self.table.item(row,col) else "") for col in range(selected.leftColumn(),selected.rightColumn()+1)))
        QApplication.clipboard().setText("\\n".join(lines))

    def _populate(self, *_):
        query = self.search.text().strip().casefold()
        rows = [r for r in self._all_rows if not query or query in " ".join(r).casefold()]
        self.table.setRowCount(len(rows))
        for ri, row in enumerate(rows):
            for ci, value in enumerate(row):
                item = QTableWidgetItem(value or "—")
                if ci == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(ri, ci, item)
        self.count.setText(f"{len(rows)} résultat(s) affiché(s) sur {len(self._all_rows)}.")


def open_person_directory(database_path: str, parent=None):
    db = open_database(database_path)
    try:
        rows = db.execute("""
            SELECT c.register_number, p.family_name, p.other_names, p.given_names,
                   p.date_of_birth, p.sex_as_recorded, p.nationality,
                   pf.local_file_reference, c.admitted_at, c.status
            FROM committal_records c
            JOIN persons p ON p.id=c.person_id
            JOIN penal_files pf ON pf.id=c.penal_file_id
            WHERE c.status IN ('registered','corrected')
            ORDER BY c.register_number DESC
        """).fetchall()
        data = [(r["register_number"], r["family_name"], r["other_names"], r["given_names"],
                 r["date_of_birth"], r["sex_as_recorded"], r["nationality"],
                 r["local_file_reference"], r["admitted_at"], r["status"]) for r in rows]
    finally:
        db.close()
    dialog = DataListDialog(database_path, "Personnes détenues",
        "Répertoire des personnes actuellement inscrites au registre d'écrou. Consultation uniquement.",
        ["N° écrou", "Nom", "Postnom", "Prénom(s)", "Date de naissance", "Sexe", "Nationalité", "Dossier pénal", "Admission", "Statut"],
        data, parent)
    dialog.exec_()


def open_alerts(database_path: str, parent=None):
    db = open_database(database_path)
    try:
        rows = db.execute("""
            SELECT a.alert_type, a.trigger_at, a.status, a.resolution_note,
                   p.family_name, p.given_names, t.title_reference, t.valid_until,
                   a.assigned_to
            FROM legal_alerts a
            JOIN persons p ON p.id=a.person_id
            JOIN detention_titles t ON t.id=a.detention_title_id
            ORDER BY a.trigger_at ASC
        """).fetchall()
        data = [("Alerte enregistrée", r["alert_type"], r["trigger_at"], r["family_name"],
                 r["given_names"], r["title_reference"], r["valid_until"], r["status"],
                 r["resolution_note"], r["assigned_to"]) for r in rows]
        today = date.today()
        limit = (today + timedelta(days=30)).isoformat()
        expiring = db.execute("""
            SELECT p.family_name, p.given_names, t.title_reference, t.valid_until
            FROM detention_titles t JOIN persons p ON p.id=t.person_id
            WHERE t.title_status='confirmed' AND t.valid_until IS NOT NULL
              AND t.valid_until >= ? AND t.valid_until <= ?
            ORDER BY t.valid_until ASC
        """, (today.isoformat(), limit)).fetchall()
        for r in expiring:
            data.append(("Échéance à examiner", "Fin de validité indiquée sur le titre",
                         r["valid_until"], r["family_name"], r["given_names"],
                         r["title_reference"], r["valid_until"], "À vérifier",
                         "Alerte indicative : vérifier l'acte et saisir l'autorité compétente. Aucune libération automatique.",
                         ""))
    finally:
        db.close()
    dialog = DataListDialog(database_path, "Échéances et alertes",
        "Alertes enregistrées et titres arrivant à échéance dans les 30 jours. Les échéances sont indicatives et nécessitent une vérification humaine.",
        ["Origine", "Type", "Date", "Nom", "Prénom(s)", "Référence du titre", "Validité", "Statut", "Note", "Assigné à"],
        data, parent)
    dialog.exec_()


def open_audit_log(database_path: str, parent=None):
    db = open_database(database_path)
    try:
        rows = db.execute("""
            SELECT a.occurred_at_utc, COALESCE(u.display_name, 'Compte non renseigné'),
                   a.action, a.entity_type, COALESCE(a.entity_id, ''),
                   COALESCE(a.reason, ''), COALESCE(a.event_hash, '')
            FROM audit_events a
            LEFT JOIN user_accounts u ON u.id=a.user_id
            ORDER BY a.occurred_at_utc DESC, a.rowid DESC
            LIMIT 1000
        """).fetchall()
        data = [tuple(r) for r in rows]
    finally:
        db.close()
    dialog = DataListDialog(database_path, "Journal de traçabilité",
        "Historique en lecture seule des opérations consignées. Les événements ne peuvent pas être modifiés depuis cet écran.",
        ["Date UTC", "Utilisateur", "Action", "Type d'objet", "Identifiant", "Motif", "Empreinte SHA-256"],
        data, parent)
    dialog.exec_()



def open_penal_files(database_path: str, parent=None, current_user=None):
    from app.services.security import require_permissions
    actor_id = (current_user or {}).get("id", "")
    db = open_database(database_path)
    try:
        require_permissions(db, actor_id, {"person.view"})
        rows = db.execute(
            """SELECT pf.local_file_reference, p.family_name, p.other_names,
                      p.given_names, f.official_name, pf.opened_at, pf.file_state,
                      pf.id
               FROM penal_files pf
               JOIN persons p ON p.id=pf.person_id
               JOIN facilities f ON f.id=pf.facility_id
               ORDER BY pf.opened_at DESC"""
        ).fetchall()
        data = [tuple(row) for row in rows]
    finally:
        db.close()
    dialog = DataListDialog(
        database_path, "Dossiers pénaux",
        "Répertoire des dossiers individuels du greffe. La consultation ne modifie aucun dossier.",
        ["Référence", "Nom", "Postnom", "Prénom(s)", "Établissement", "Ouvert le", "État", "ID interne"],
        data, parent
    )
    dialog.table.setColumnHidden(7, True)
    dialog.exec_()


def open_documents(database_path: str, parent=None, current_user=None):
    from app.services.security import require_permissions
    actor_id = (current_user or {}).get("id", "")
    db = open_database(database_path)
    try:
        require_permissions(db, actor_id, {"document.view"})
        rows = db.execute(
            """SELECT d.document_category, d.original_filename, d.received_at,
                      d.verification_status, p.family_name, p.given_names,
                      d.owner_entity_id, d.id
               FROM documents d
               LEFT JOIN persons p ON d.owner_entity_type='person' AND p.id=d.owner_entity_id
               ORDER BY d.uploaded_at DESC"""
        ).fetchall()
        data = [tuple(row) for row in rows]
    finally:
        db.close()
    dialog = DataListDialog(
        database_path, "Documents du greffe",
        "Index des pièces enregistrées. Les fichiers restent chiffrés et leur contenu n'est accessible qu'au moyen du service documentaire autorisé.",
        ["Catégorie", "Nom original", "Reçu le", "Vérification", "Nom", "Prénom(s)", "ID personne", "ID document"],
        data, parent
    )
    dialog.table.setColumnHidden(6, True)
    dialog.table.setColumnHidden(7, True)
    dialog.exec_()



def open_import_history(database_path: str, parent=None, current_user=None):
    from app.services.security import require_permissions
    actor_id = (current_user or {}).get("id", "")
    db = open_database(database_path)
    try:
        require_permissions(db, actor_id, {"person.register"})
        rows = db.execute(
            """SELECT b.started_at, b.source_name, b.source_type, u.display_name,
                      b.rows_examined, b.rows_imported, b.rows_duplicated,
                      b.status, b.reason, b.id
               FROM import_batches b JOIN user_accounts u ON u.id=b.actor_id
               ORDER BY b.started_at DESC"""
        ).fetchall()
        data = [tuple(row) for row in rows]
    finally:
        db.close()
    dialog = DataListDialog(
        database_path, "Historique des importations",
        "Historique des migrations Excel, CSV et Access. Les rapports sont conservés pour la traçabilité.",
        ["Date", "Fichier source", "Format", "Utilisateur", "Lignes examinées",
         "Importées", "Doublons", "Résultat", "Motif", "ID opération"],
        data, parent
    )
    dialog.table.setColumnHidden(9, True)
    dialog.exec_()
