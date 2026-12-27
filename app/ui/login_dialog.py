"""First-run administrator setup and local login dialog."""
from __future__ import annotations

from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox, QFrame
)

from app.services.authentication import (
    AuthenticationError, account_count, authenticate, create_initial_administrator
)


class LoginDialog(QDialog):
    def __init__(self, database_path: str, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.user = None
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
        subtitle = QLabel("Gestion pénitentiaire locale et sécurisée")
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
        form.addRow("Identifiant", self.username)
        self.display_row = form.addRow("Nom complet", self.display_name)
        form.addRow("Mot de passe", self.password)
        self.confirm_row = form.addRow("Confirmation", self.confirm)
        form_root.addLayout(form)
        self.submit = QPushButton()
        self.submit.clicked.connect(self.submit_form)
        form_root.addWidget(self.submit)
        root.addWidget(panel)
        self.first_run = account_count(self._db()) == 0
        self.display_name.setVisible(self.first_run)
        self.confirm.setVisible(self.first_run)
        self._set_row_visible(form, self.display_row, self.first_run)
        self._set_row_visible(form, self.confirm_row, self.first_run)
        if self.first_run:
            self.heading.setText("Créer le compte administrateur")
            self.note.setText("Première utilisation : créez le compte principal. Aucun mot de passe par défaut n'est installé.")
            self.submit.setText("Créer le compte et ouvrir PKANGBAYI")
        else:
            self.heading.setText("Connexion")
            self.note.setText("Saisissez vos identifiants pour accéder aux données de cet ordinateur.")
            self.submit.setText("Se connecter")
        self.password.returnPressed.connect(self.submit_form)
        self.confirm.returnPressed.connect(self.submit_form)
        self.username.setFocus()

    @staticmethod
    def _set_row_visible(form, row, visible):
        label = form.labelForField(row) if False else None
        item = form.itemAt(row, QFormLayout.LabelRole)
        field = form.itemAt(row, QFormLayout.FieldRole)
        if item and item.widget():
            item.widget().setVisible(visible)
        if field and field.widget():
            field.widget().setVisible(visible)

    def _db(self):
        from app.database import open_database
        return open_database(self.database_path)

    def submit_form(self):
        db = self._db()
        try:
            if self.first_run:
                if self.password.text() != self.confirm.text():
                    raise AuthenticationError("Les deux mots de passe ne correspondent pas.")
                user_id = create_initial_administrator(
                    db, username=self.username.text(), display_name=self.display_name.text(),
                    password=self.password.text()
                )
                self.user = authenticate(db, username=self.username.text(), password=self.password.text())
            else:
                self.user = authenticate(db, username=self.username.text(), password=self.password.text())
            self.accept()
        except AuthenticationError as exc:
            QMessageBox.warning(self, "Accès refusé", str(exc))
        except Exception as exc:
            QMessageBox.critical(self, "Erreur", f"Impossible d'ouvrir la session.\n{exc}")
        finally:
            db.close()
