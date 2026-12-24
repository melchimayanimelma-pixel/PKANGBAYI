from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QMainWindow, QFrame, QHBoxLayout, QVBoxLayout, QWidget, QPushButton, QSizePolicy

class MainWindow(QMainWindow):
    """Première interface de bureau PKANGBAYI, enrichie à chaque étape."""
    def __init__(self, database_path: str) -> None:
        super().__init__()
        self.setWindowTitle("PKANGBAYI — Gestion pénitentiaire")
        self.resize(1180, 760)
        self.setMinimumSize(900, 620)
        root = QWidget()
        root.setObjectName("root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(22, 28, 18, 22)
        brand = QLabel("PKANGBAYI")
        brand.setObjectName("brand")
        side.addWidget(brand)
        subtitle = QLabel("GESTION PÉNITENTIAIRE")
        subtitle.setObjectName("sideCaption")
        side.addWidget(subtitle)
        side.addSpacing(28)
        for label in ("Vue générale", "Registre d'écrou", "Personnes détenues", "Dossiers pénaux", "Titres de détention", "Documents", "Journal de traçabilité"):
            item = QPushButton(label)
            item.setObjectName("navItem")
            item.setEnabled(False)
            item.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            side.addWidget(item)
        side.addStretch()
        offline = QLabel("●  MODE HORS LIGNE")
        offline.setObjectName("offline")
        side.addWidget(offline)
        content = QWidget()
        content.setObjectName("content")
        body = QVBoxLayout(content)
        body.setContentsMargins(38, 32, 38, 30)
        body.setSpacing(20)
        top = QHBoxLayout()
        heading = QVBoxLayout()
        title = QLabel("Bienvenue dans PKANGBAYI")
        title.setObjectName("pageTitle")
        description = QLabel("Votre environnement local de gestion pénitentiaire.")
        description.setObjectName("muted")
        heading.addWidget(title)
        heading.addWidget(description)
        top.addLayout(heading)
        top.addStretch()
        tag = QLabel("VERSION DE DÉVELOPPEMENT")
        tag.setObjectName("versionTag")
        top.addWidget(tag, alignment=Qt.AlignTop)
        body.addLayout(top)
        notice = QFrame()
        notice.setObjectName("notice")
        notice_layout = QVBoxLayout(notice)
        notice_layout.setContentsMargins(22, 20, 22, 20)
        notice_title = QLabel("Base locale initialisée")
        notice_title.setObjectName("cardTitle")
        notice_text = QLabel("PKANGBAYI fonctionne sur cet ordinateur. Les données restent locales. Aucune connexion Internet, caméra ou lecteur d'empreintes n'est nécessaire.")
        notice_text.setObjectName("muted")
        notice_text.setWordWrap(True)
        notice_layout.addWidget(notice_title)
        notice_layout.addWidget(notice_text)
        body.addWidget(notice)
        section = QLabel("ÉTAT DU PROJET")
        section.setObjectName("sectionLabel")
        body.addWidget(section)
        cards = QHBoxLayout()
        for number, name, detail in (("01", "Fondations", "Base SQLite et migrations"), ("02", "Dossiers", "Écrans métier en construction"), ("03", "Sécurité", "Rôles et traçabilité en cours")):
            card = QFrame()
            card.setObjectName("infoCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(20, 18, 20, 18)
            n = QLabel(number); n.setObjectName("cardNumber")
            t = QLabel(name); t.setObjectName("cardTitle")
            d = QLabel(detail); d.setObjectName("muted"); d.setWordWrap(True)
            layout.addWidget(n); layout.addWidget(t); layout.addWidget(d)
            cards.addWidget(card)
        body.addLayout(cards)
        body.addStretch()
        footer = QLabel(f"Base de données locale : {database_path}")
        footer.setObjectName("footer")
        footer.setTextInteractionFlags(Qt.TextSelectableByMouse)
        body.addWidget(footer)
        outer.addWidget(sidebar)
        outer.addWidget(content, 1)
        self.setCentralWidget(root)
        self.setStyleSheet("""
            QWidget#root { background: #f3f5f9; color: #172033; font-family: 'Segoe UI'; }
            QFrame#sidebar { background: #14243b; }
            QLabel#brand { color: white; font-size: 23px; font-weight: 800; letter-spacing: 1px; }
            QLabel#sideCaption { color: #9eafc5; font-size: 9px; font-weight: 700; letter-spacing: 1.5px; }
            QPushButton#navItem { color: #d5dfeb; background: transparent; border: 0; text-align: left; padding: 12px 10px; border-radius: 7px; font-size: 13px; }
            QPushButton#navItem:disabled { color: #d5dfeb; }
            QLabel#offline { color: #8be0b2; font-size: 10px; font-weight: 700; }
            QLabel#pageTitle { color: #172033; font-size: 27px; font-weight: 750; }
            QLabel#muted { color: #64748b; font-size: 13px; }
            QLabel#versionTag { color: #375b91; background: #e3ebf8; border-radius: 12px; padding: 8px 12px; font-size: 9px; font-weight: 800; }
            QFrame#notice, QFrame#infoCard { background: white; border: 1px solid #e2e8f0; border-radius: 12px; }
            QLabel#cardTitle { color: #1c2b42; font-size: 16px; font-weight: 700; }
            QLabel#sectionLabel { color: #64748b; font-size: 10px; font-weight: 800; letter-spacing: 1.2px; }
            QLabel#cardNumber { color: #3b68a2; font-size: 23px; font-weight: 800; }
            QLabel#footer { color: #94a3b8; font-size: 10px; }
        """)
