from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide2.QtWidgets import (
    QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout, QInputDialog
)

from app.services.backup_restore import BackupError, create_backup, restore_backup


class BackupRestoreDialog(QDialog):
    """Encrypted USB backup and controlled full restoration."""

    def __init__(self, database_path: str, parent=None):
        super().__init__(parent)
        self.database_path = Path(database_path)
        self.storage_root = self.database_path.parent / "pkangbayi_documents"
        self.setWindowTitle("PKANGBAYI | Sauvegarde et restauration")
        self.resize(760, 430)
        self.setMinimumSize(620, 360)
        root = QVBoxLayout(self)
        title = QLabel("Sauvegarde et restauration")
        title.setStyleSheet("font-size:28px;font-weight:800;color:#173b66;")
        note = QLabel(
            "Les sauvegardes contiennent la base locale, les pièces chiffrées et la clé "
            "documentaire protégée pour une restauration sur un autre profil Windows. "
            "Conservez le mot de passe séparément : il ne peut pas être récupéré."
        )
        note.setWordWrap(True)
        note.setStyleSheet("background:#fff4df;color:#80551b;padding:12px;border-radius:7px;")
        root.addWidget(title)
        root.addWidget(note)

        backup_panel = QVBoxLayout()
        backup_title = QLabel("Créer une sauvegarde chiffrée")
        backup_title.setStyleSheet("font-size:19px;font-weight:700;")
        backup_panel.addWidget(backup_title)
        backup_desc = QLabel("Choisissez une clé USB comme destination du fichier .pkb.")
        backup_panel.addWidget(backup_desc)
        backup_button = QPushButton("Créer une sauvegarde sur clé USB")
        backup_button.clicked.connect(self.create)
        backup_panel.addWidget(backup_button)
        root.addLayout(backup_panel)

        restore_panel = QVBoxLayout()
        restore_title = QLabel("Restaurer une sauvegarde")
        restore_title.setStyleSheet("font-size:19px;font-weight:700;")
        restore_panel.addWidget(restore_title)
        restore_desc = QLabel(
            "La restauration remplace la base locale et le coffre documentaire actuels. "
            "Une sauvegarde de sécurité des données actuelles sera créée avant le remplacement."
        )
        restore_desc.setWordWrap(True)
        restore_panel.addWidget(restore_desc)
        restore_button = QPushButton("Restaurer depuis un fichier .pkb")
        restore_button.clicked.connect(self.restore)
        restore_panel.addWidget(restore_button)
        root.addLayout(restore_panel)
        root.addStretch()
        close = QPushButton("Fermer")
        close.clicked.connect(self.accept)
        root.addWidget(close)
        self.setStyleSheet("""
            QDialog{background:#f4f6fa;color:#17243a;font-family:'Segoe UI';}
            QPushButton{background:white;color:#24466f;border:1px solid #cbd6e4;border-radius:7px;padding:12px 16px;min-height:38px;font-weight:600;}
            QPushButton:hover{background:#eaf1fb;}
        """)

    def _password(self, title: str) -> str | None:
        value, ok = QInputDialog.getText(
            self, title, "Mot de passe de sauvegarde (12 caractères minimum) :",
            QLineEdit.Password
        )
        return value if ok else None

    def create(self):
        destination, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer la sauvegarde sur la clé USB", "PKANGBAYI-backup.pkb",
            "Sauvegarde PKANGBAYI (*.pkb)"
        )
        if not destination:
            return
        if not destination.lower().endswith(".pkb"):
            destination += ".pkb"
        password = self._password("Protéger la sauvegarde")
        if password is None:
            return
        confirmation = self._password("Confirmer le mot de passe")
        if confirmation is None:
            return
        if password != confirmation:
            QMessageBox.warning(self, "Mot de passe différent", "Les deux mots de passe ne correspondent pas.")
            return
        try:
            result = create_backup(
                self.database_path, self.storage_root, destination, password
            )
            QMessageBox.information(
                self, "Sauvegarde terminée",
                f"Sauvegarde créée et chiffrée.\n\nFichier : {result['path']}\n"
                f"Taille : {result['size_bytes']:,} octets\nSHA-256 : {result['sha256']}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Échec de la sauvegarde", str(exc))

    def restore(self):
        source, _ = QFileDialog.getOpenFileName(
            self, "Choisir une sauvegarde PKANGBAYI", "", "Sauvegarde PKANGBAYI (*.pkb)"
        )
        if not source:
            return
        password = self._password("Déverrouiller la sauvegarde")
        if password is None:
            return
        answer = QMessageBox.warning(
            self, "Remplacer les données locales ?",
            "La restauration va remplacer les données locales actuelles. "
            "Une sauvegarde de sécurité sera créée avant cette opération. "
            "Ne fermez pas Windows pendant la restauration.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        safety_name = "PKANGBAYI-avant-restauration-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".pkb"
        safety_path = self.database_path.parent / safety_name
        try:
            create_backup(self.database_path, self.storage_root, safety_path, password)
            restore_backup(source, self.database_path, self.storage_root, password)
            QMessageBox.information(
                self, "Restauration terminée",
                "Les données et documents ont été restaurés. Une copie de sécurité des anciennes "
                f"données est conservée ici :\n{safety_path}\n\nFermez puis relancez PKANGBAYI "
                "pour reprendre le travail avec la base restaurée."
            )
            self.accept()
        except Exception as exc:
            QMessageBox.critical(
                self, "Restauration interrompue",
                f"La restauration n'a pas été confirmée. Vérifiez les données avant de continuer.\n\n{exc}"
            )
