"""First-run greffier setup, local login and mandatory password renewal."""
from __future__ import annotations

from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox, QFrame
)
from app.services.authentication import (
    AuthenticationError, account_count, authenticate,
    change_password, create_initial_administrator
)


class LoginDialog(QDialog):
    def __init__(self, database_path: str, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.user = None
        self._password_change_required = False
        self._current_password = None
        self.setWindowTitle("PKANGBAYI — Accès sécurisé")
        self.setMinimumWidth(480)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog{background:#f3f6fb;font-family:'Segoe UI';}
            QLabel#brand{font-size:25px;font-weight:800;color:#183d68;}
            QLabel#subtitle{font-size:15px;color:#64748b;}
            QFrame#panel{background:white;border:1px solid #dfe7f1;border-radius:14px;}
            QLabel{font-size:15px;color:#26364d;}
            QLineEdit{background:#fff;border:1px solid #cbd5e1;border-radius:7px;padding:11px;font-size:16px;min-height:24px;}
            QLineEdit:focus{border:2px solid #3974d8;}
            QPushButton{background:#245eb5;color:white;border:0;border-radius:8px;padding:12px;font-size:16px;font-weight:700;min-height:25px;}
            QPushButton:hover{background:#174b98;}
            QLabel#note{font-size:13px;color:#64748b;}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 26, 28, 26)
        root.setSpacing(14)
        brand = QLabel("PKANGBAYI")
        brand.setObjectName("brand")
        subtitle = QLabel("Outil professionnel réservé au greffe pénitentiaire")
        subtitle.setObjectName("subtitle")
        root.addWidget(brand)
        root.addWidget(subtitle)
        panel = QFrame()
        panel.setObjectName("panel")
        form_root = QVBoxLayout(panel)
        form_root.setContentsMargins(22, 22, 22, 22)
        form_root.setSpacing(14)
        self.heading = QLabel()
        self.heading.setStyleSheet("font-size:21px;font-weight:800;color:#172c49;")
        self.note = QLabel()
        self.note.setObjectName("note")
        self.note.setWordWrap(True)
        form_root.addWidget(self.heading)
        form_root.addWidget(self.note)
        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Nom d'utilisateur")
        self.display_name = QLineEdit()
        self.display_name.setPlaceholderText("Nom et prénom")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("Mot de passe")
        self.confirm = QLineEdit()
        self.confirm.setEchoMode(QLineEdit.Password)
        self.confirm.setPlaceholderText("Confirmer le mot de passe")
        self.display_label = QLabel("Nom complet")
        self.confirm_label = QLabel("Confirmation")
        form.addRow("Identifiant", self.username)
        form.addRow(self.display_label, self.display_name)
        form.addRow("Mot de passe", self.password)
        form.addRow(self.confirm_label, self.confirm)
        form_root.addLayout(form)
        self.submit = QPushButton()
        self.submit.clicked.connect(self.submit_form)
        form_root.addWidget(self.submit)
        root.addWidget(panel)
        db = self._db()
        try:
            self.first_run = account_count(db) == 0
        finally:
            db.close()
        for widget in (self.display_label, self.display_name, self.confirm_label, self.confirm):
            widget.setVisible(self.first_run)
        if self.first_run:
            self.heading.setText("Créer le compte du greffier principal")
            self.note.setText("Première utilisation : créez le compte principal du greffe. Aucun mot de passe par défaut n'est installé.")
            self.submit.setText("Créer le compte et ouvrir PKANGBAYI")
        else:
            self.heading.setText("Connexion du greffier")
            self.note.setText("Saisissez vos identifiants pour accéder aux dossiers locaux.")
            self.submit.setText("Se connecter")
        self.password.returnPressed.connect(self.submit_form)
        self.confirm.returnPressed.connect(self.submit_form)
        self.username.setFocus()

    def _db(self):
        from app.database import open_database
        return open_database(self.database_path)

    def submit_form(self):
        db = self._db()
        try:
            if self._password_change_required:
                if self.password.text() != self.confirm.text():
                    raise AuthenticationError("Les deux nouveaux mots de passe ne correspondent pas.")
                change_password(db, user_id=self.user["id"],
                                current_password=self._current_password,
                                new_password=self.password.text())
                self.user["must_change_password"] = False
                self._current_password = None
                self.accept()
                return

            if self.first_run:
                if self.password.text() != self.confirm.text():
                    raise AuthenticationError("Les deux mots de passe ne correspondent pas.")
                create_initial_administrator(
                    db, username=self.username.text(), display_name=self.display_name.text(),
                    password=self.password.text()
                )
            self.user = authenticate(db, username=self.username.text(), password=self.password.text())
            if self.user["must_change_password"]:
                self._current_password = self.password.text()
                self._password_change_required = True
                self.heading.setText("Changer le mot de passe obligatoire")
                self.note.setText("Avant d'accéder au logiciel, remplacez le mot de passe initial par un mot de passe personnel d'au moins 12 caractères.")
                self.username.setVisible(False)
                self.display_label.setVisible(False)
                self.display_name.setVisible(False)
                self.password.clear()
                self.password.setPlaceholderText("Nouveau mot de passe (12 caractères minimum)")
                self.confirm.clear()
                self.confirm.setPlaceholderText("Confirmer le nouveau mot de passe")
                self.confirm_label.setVisible(True)
                self.confirm.setVisible(True)
                self.submit.setText("Enregistrer et accéder au logiciel")
                self.password.setFocus()
                return
            self.accept()
        except AuthenticationError as exc:
            QMessageBox.warning(self, "Accès refusé", str(exc))
        except Exception as exc:
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir la session.\n{exc}")
        finally:
            db.close()
