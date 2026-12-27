"""Account management dialog for authorized administrators and directors."""
from __future__ import annotations

from PySide2.QtCore import Qt
from PySide2.QtGui import QKeySequence
from PySide2.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QFrame, QShortcut
)
from app.database import open_database
from app.services.account_management import (
    AccountManagementError, create_account, list_accounts, set_account_active
)


class AccountManagementDialog(QDialog):
    def __init__(self, database_path: str, current_user: dict, parent=None):
        super().__init__(parent)
        self.database_path = database_path
        self.current_user = current_user
        self.setWindowTitle("PKANGBAYI — Comptes et rôles")
        self.resize(1040, 700)
        self.setMinimumSize(760, 560)
        self.setStyleSheet("""
            QDialog{background:#f3f6fb;font-family:'Segoe UI';}
            QLabel{color:#26364d;font-size:15px;}
            QLabel#title{font-size:27px;font-weight:800;color:#172c49;}
            QLabel#sub{color:#718096;font-size:14px;}
            QFrame#panel{background:white;border:1px solid #dfe7f1;border-radius:12px;}
            QLineEdit,QComboBox{background:white;border:1px solid #cbd5e1;border-radius:7px;padding:10px;font-size:15px;min-height:24px;}
            QPushButton{background:#245eb5;color:white;border:0;border-radius:7px;padding:11px 16px;font-size:15px;font-weight:700;min-height:24px;}
            QPushButton#secondary{background:#eaf0f8;color:#28476d;border:1px solid #d6e0ec;}
            QPushButton#danger{background:#a83d45;}
            QTableWidget{background:white;border:0;gridline-color:#e8edf4;font-size:14px;selection-background-color:#dce9fb;selection-color:#18385f;}
            QHeaderView::section{background:#edf2f8;color:#52647d;padding:11px;border:0;font-size:12px;font-weight:800;}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(14)
        heading = QLabel("Comptes utilisateurs")
        heading.setObjectName("title")
        subtitle = QLabel("Créer les accès locaux, attribuer un rôle et suspendre un compte si nécessaire.")
        subtitle.setObjectName("sub")
        root.addWidget(heading)
        root.addWidget(subtitle)
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)
        section = QLabel("Répertoire des comptes")
        section.setStyleSheet("font-size:18px;font-weight:800;")
        layout.addWidget(section)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["NOM COMPLET", "IDENTIFIANT", "RÔLE", "ÉTAT", "DERNIÈRE CONNEXION"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setMinimumHeight(220)
        layout.addWidget(self.table)
        actions = QHBoxLayout()
        self.refresh_button = QPushButton("Actualiser")
        self.refresh_button.setObjectName("secondary")
        self.refresh_button.clicked.connect(self.refresh)
        self.toggle_button = QPushButton("Désactiver le compte sélectionné")
        self.toggle_button.setObjectName("danger")
        self.toggle_button.clicked.connect(self.toggle_selected)
        actions.addWidget(self.refresh_button)
        actions.addStretch()
        actions.addWidget(self.toggle_button)
        layout.addLayout(actions)
        root.addWidget(panel, 1)
        form_panel = QFrame()
        form_panel.setObjectName("panel")
        form_layout = QVBoxLayout(form_panel)
        form_layout.setContentsMargins(18, 16, 18, 16)
        form_layout.setSpacing(10)
        form_title = QLabel("Créer un compte")
        form_title.setStyleSheet("font-size:18px;font-weight:800;")
        form_layout.addWidget(form_title)
        form = QFormLayout()
        form.setVerticalSpacing(10)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nom et prénom de l'utilisateur")
        self.username = QLineEdit()
        self.username.setPlaceholderText("Ex. greffier.mukendi")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("12 caractères minimum")
        self.role = QComboBox()
        self.role.addItem("Greffier — dossiers et registre", "greffier")
        self.role.addItem("Directeur — supervision et vérification", "directeur")
        self.role.addItem("Surveillant — consultation limitée", "surveillant")
        form.addRow("Nom complet", self.name)
        form.addRow("Identifiant", self.username)
        form.addRow("Mot de passe initial", self.password)
        form.addRow("Rôle", self.role)
        form_layout.addLayout(form)
        bottom = QHBoxLayout()
        note = QLabel("L'utilisateur devra utiliser ce mot de passe pour sa première connexion. Communiquez-le de manière confidentielle.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#718096;font-size:13px;")
        self.create_button = QPushButton("Créer le compte")
        self.create_button.clicked.connect(self.create_selected)
        bottom.addWidget(note, 1)
        bottom.addWidget(self.create_button)
        form_layout.addLayout(bottom)
        root.addWidget(form_panel)
        self.shortcut = QShortcut(QKeySequence.Find, self)
        self.shortcut.activated.connect(self.username.setFocus)
        self.refresh()

    def _db(self):
        return open_database(self.database_path)

    def refresh(self):
        db = self._db()
        try:
            rows = list_accounts(db, self.current_user["id"])
        except Exception as exc:
            QMessageBox.warning(self, "Accès refusé", str(exc))
            self.reject()
            return
        finally:
            db.close()
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [
                row["display_name"], row["username"], row["roles"],
                "Actif" if row["active"] else "Désactivé",
                (row["last_login_at"] or "Jamais connecté").replace("T", " ")[:16]
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.UserRole, row["id"])
                self.table.setItem(index, col, item)
        self.toggle_button.setEnabled(bool(rows))
        self.toggle_button.setText("Désactiver le compte sélectionné")

    def create_selected(self):
        db = self._db()
        try:
            create_account(
                db, actor_id=self.current_user["id"], username=self.username.text(),
                display_name=self.name.text(), password=self.password.text(),
                role_code=self.role.currentData()
            )
            QMessageBox.information(self, "Compte créé", "Le compte a été créé. Le mot de passe initial doit être communiqué de façon confidentielle.")
            self.name.clear()
            self.username.clear()
            self.password.clear()
            self.refresh()
        except (AccountManagementError, Exception) as exc:
            QMessageBox.warning(self, "Création impossible", str(exc))
        finally:
            db.close()

    def toggle_selected(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez d'abord un compte.")
            return
        user_id = self.table.item(row, 0).data(Qt.UserRole)
        status = self.table.item(row, 3).text()
        activate = status != "Actif"
        label = "réactiver" if activate else "désactiver"
        if QMessageBox.question(self, "Confirmer", f"Voulez-vous {label} ce compte ?") != QMessageBox.Yes:
            return
        db = self._db()
        try:
            set_account_active(db, actor_id=self.current_user["id"],
                               target_user_id=user_id, active=activate)
            self.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "Opération impossible", str(exc))
        finally:
            db.close()
