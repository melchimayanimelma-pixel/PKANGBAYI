from PySide2.QtCore import Qt
from PySide2.QtWidgets import (
    QLabel, QMainWindow, QFrame, QHBoxLayout, QVBoxLayout, QWidget,
    QPushButton, QSizePolicy, QSpacerItem
)


class MainWindow(QMainWindow):
    """Tableau de bord initial PKANGBAYI — interface professionnelle hors ligne."""

    def __init__(self, database_path: str) -> None:
        super().__init__()
        self.database_path = database_path
        self.setWindowTitle("PKANGBAYI | Administration pénitentiaire")
        self.resize(1540, 940)
        self.setMinimumSize(1320, 820)

        root = QWidget()
        root.setObjectName("root")
        shell = QHBoxLayout(root)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # Barre latérale
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(286)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 26, 18, 22)
        side.setSpacing(7)

        brand_row = QHBoxLayout()
        brand_mark = QLabel("P")
        brand_mark.setObjectName("brandMark")
        brand_text = QVBoxLayout()
        brand = QLabel("PKANGBAYI")
        brand.setObjectName("brand")
        brand_sub = QLabel("SYSTÈME DE GESTION PÉNITENTIAIRE")
        brand_sub.setObjectName("brandSub")
        brand_text.addWidget(brand)
        brand_text.addWidget(brand_sub)
        brand_row.addWidget(brand_mark)
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        side.addLayout(brand_row)
        side.addSpacing(30)

        nav_caption = QLabel("ESPACE DE TRAVAIL")
        nav_caption.setObjectName("navCaption")
        side.addWidget(nav_caption)

        nav_items = [
            ("⌂", "Tableau de bord", True),
            ("▤", "Registre d'écrou", False),
            ("♙", "Personnes détenues", False),
            ("▣", "Dossiers pénaux", False),
            ("⚖", "Titres de détention", False),
            ("▧", "Documents", False),
            ("◷", "Échéances et alertes", False),
            ("≡", "Journal de traçabilité", False),
        ]
        for glyph, label, active in nav_items:
            button = QPushButton(f"  {glyph}     {label}")
            button.setObjectName("navActive" if active else "navDisabled")
            button.setCursor(Qt.PointingHandCursor if active else Qt.ArrowCursor)
            enabled_modules = {
                "Registre d'écrou": self.open_committal_register,
                "Personnes détenues": self.open_person_directory,
                "Échéances et alertes": self.open_alerts,
                "Journal de traçabilité": self.open_audit_log,
            }
            button.setEnabled(active or label in enabled_modules)
            if label in enabled_modules:
                button.setCursor(Qt.PointingHandCursor)
                button.clicked.connect(enabled_modules[label])
            button.setMinimumHeight(50)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            side.addWidget(button)

        side.addSpacing(20)
        future = QLabel("AUTRES ESPACES")
        future.setObjectName("navCaption")
        side.addWidget(future)
        settings = QPushButton("  ⚙     Paramètres")
        settings.setObjectName("navDisabled")
        settings.setEnabled(False)
        settings.setMinimumHeight(50)
        side.addWidget(settings)
        side.addStretch()

        system_card = QFrame()
        system_card.setObjectName("systemCard")
        system_layout = QVBoxLayout(system_card)
        system_layout.setContentsMargins(14, 13, 14, 13)
        system_layout.setSpacing(7)
        status_row = QHBoxLayout()
        dot = QLabel("●")
        dot.setObjectName("statusDot")
        status = QLabel("SYSTÈME HORS LIGNE")
        status.setObjectName("statusText")
        status_row.addWidget(dot)
        status_row.addWidget(status)
        status_row.addStretch()
        system_layout.addLayout(status_row)
        local = QLabel("Données conservées sur cet ordinateur.")
        local.setObjectName("systemHint")
        local.setWordWrap(True)
        system_layout.addWidget(local)
        side.addWidget(system_card)

        # Zone principale
        content = QWidget()
        content.setObjectName("content")
        body = QVBoxLayout(content)
        body.setContentsMargins(34, 27, 34, 24)
        body.setSpacing(20)

        topbar = QHBoxLayout()
        breadcrumb = QVBoxLayout()
        eyebrow = QLabel("PKANGBAYI  /  ESPACE DE TRAVAIL")
        eyebrow.setObjectName("eyebrow")
        title = QLabel("Tableau de bord")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Vue d'ensemble de votre environnement de gestion.")
        subtitle.setObjectName("pageSubtitle")
        breadcrumb.addWidget(eyebrow)
        breadcrumb.addWidget(title)
        breadcrumb.addWidget(subtitle)
        topbar.addLayout(breadcrumb)
        topbar.addStretch()

        profile = QFrame()
        profile.setObjectName("profilePill")
        profile_layout = QHBoxLayout(profile)
        profile_layout.setContentsMargins(12, 8, 14, 8)
        avatar = QLabel("A")
        avatar.setObjectName("avatar")
        profile_names = QVBoxLayout()
        profile_name = QLabel("Administrateur")
        profile_name.setObjectName("profileName")
        profile_role = QLabel("Session locale")
        profile_role.setObjectName("profileRole")
        profile_names.addWidget(profile_name)
        profile_names.addWidget(profile_role)
        profile_layout.addWidget(avatar)
        profile_layout.addLayout(profile_names)
        topbar.addWidget(profile, alignment=Qt.AlignTop)
        body.addLayout(topbar)

        welcome = QFrame()
        welcome.setObjectName("welcome")
        welcome_layout = QHBoxLayout(welcome)
        welcome_layout.setContentsMargins(25, 22, 25, 22)
        welcome_text = QVBoxLayout()
        welcome_title = QLabel("Bienvenue dans PKANGBAYI")
        welcome_title.setObjectName("welcomeTitle")
        welcome_desc = QLabel(
            "Votre espace de travail est prêt. Les modules seront activés progressivement "
            "après validation de leurs règles métier et de sécurité."
        )
        welcome_desc.setObjectName("welcomeDesc")
        welcome_desc.setWordWrap(True)
        welcome_text.addWidget(welcome_title)
        welcome_text.addSpacing(5)
        welcome_text.addWidget(welcome_desc)
        welcome_layout.addLayout(welcome_text, 1)
        ready = QLabel("●  ENVIRONNEMENT INITIALISÉ")
        ready.setObjectName("readyTag")
        welcome_layout.addWidget(ready, alignment=Qt.AlignVCenter)
        body.addWidget(welcome)

        section_row = QHBoxLayout()
        section = QLabel("VOTRE ENVIRONNEMENT")
        section.setObjectName("sectionTitle")
        section_row.addWidget(section)
        section_row.addStretch()
        section_hint = QLabel("État des composants")
        section_hint.setObjectName("sectionHint")
        section_row.addWidget(section_hint)
        body.addLayout(section_row)

        cards = QHBoxLayout()
        cards.setSpacing(14)
        card_data = [
            ("01", "Base de données", "Initialisée", "Stockage local SQLite", "●", "green"),
            ("02", "Modules métier", "En préparation", "Registres et dossiers", "◷", "blue"),
            ("03", "Contrôle d'accès", "À configurer", "Comptes et permissions", "⌑", "amber"),
        ]
        for number, name, state, detail, symbol, color in card_data:
            card = QFrame()
            card.setObjectName("metricCard")
            card.setMinimumHeight(158)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(18, 17, 18, 17)
            layout.setSpacing(8)
            row = QHBoxLayout()
            num = QLabel(number)
            num.setObjectName("cardIndex")
            row.addWidget(num)
            row.addStretch()
            icon = QLabel(symbol)
            icon.setObjectName("icon" + color.capitalize())
            row.addWidget(icon)
            layout.addLayout(row)
            name_label = QLabel(name)
            name_label.setObjectName("metricName")
            state_label = QLabel(state)
            state_label.setObjectName("state" + color.capitalize())
            detail_label = QLabel(detail)
            detail_label.setObjectName("metricDetail")
            layout.addWidget(name_label)
            layout.addWidget(state_label)
            layout.addWidget(detail_label)
            cards.addWidget(card, 1)
        body.addLayout(cards)

        lower = QHBoxLayout()
        lower.setSpacing(14)
        activity = QFrame()
        activity.setObjectName("panel")
        activity_layout = QVBoxLayout(activity)
        activity_layout.setContentsMargins(20, 18, 20, 18)
        activity_layout.setSpacing(12)
        activity_title = QLabel("Activité récente")
        activity_title.setObjectName("panelTitle")
        activity_layout.addWidget(activity_title)
        empty = QLabel("Aucune activité enregistrée pour le moment.\nLes opérations apparaîtront ici après l'activation des modules.")
        empty.setObjectName("emptyState")
        empty.setWordWrap(True)
        activity_layout.addWidget(empty)
        activity_layout.addStretch()
        lower.addWidget(activity, 3)

        quick = QFrame()
        quick.setObjectName("panel")
        quick_layout = QVBoxLayout(quick)
        quick_layout.setContentsMargins(20, 18, 20, 18)
        quick_layout.setSpacing(11)
        quick_title = QLabel("Informations système")
        quick_title.setObjectName("panelTitle")
        quick_layout.addWidget(quick_title)
        for key, value in [
            ("Mode", "100 % hors ligne"),
            ("Base locale", "SQLite"),
            ("Contrôle biométrique", "Non requis"),
            ("Version", "0.1.1 — développement"),
        ]:
            line = QHBoxLayout()
            k = QLabel(key)
            k.setObjectName("infoKey")
            v = QLabel(value)
            v.setObjectName("infoValue")
            line.addWidget(k)
            line.addStretch()
            line.addWidget(v)
            quick_layout.addLayout(line)
        lower.addWidget(quick, 2)
        body.addLayout(lower, 1)

        footer = QHBoxLayout()
        foot = QLabel("PKANGBAYI  •  Application locale sécurisée en cours de développement")
        foot.setObjectName("footer")
        path = QLabel("Base : " + database_path)
        path.setObjectName("footerPath")
        path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        footer.addWidget(foot)
        footer.addStretch()
        footer.addWidget(path)
        body.addLayout(footer)

        shell.addWidget(sidebar)
        shell.addWidget(content, 1)
        self.setCentralWidget(root)

        self.setStyleSheet("""
            QWidget#root { background: #f4f6fa; color: #17243a; font-family: "Segoe UI"; font-size: 15px; }
            QFrame#sidebar { background: #101f35; }
            QLabel#brandMark { background: #2563eb; color: white; border-radius: 10px; min-width: 38px; max-width: 38px; min-height: 38px; max-height: 38px; font-size: 25px; font-weight: 800; qproperty-alignment: AlignCenter; }
            QLabel#brand { color: #ffffff; font-size: 23px; font-weight: 800; letter-spacing: 1px; }
            QLabel#brandSub { color: #91a4bf; font-size:18px; font-weight: 700; letter-spacing: 1px; }
            QLabel#navCaption { color: #7186a3; font-size:19px; font-weight: 800; letter-spacing: 1.5px; padding: 4px 9px; }
            QPushButton#navActive { color: #ffffff; background: #24466f; border: 1px solid #315987; border-radius: 8px; text-align: left; padding: 12px 13px; font-size: 16px; font-weight: 700; }
            QPushButton#navDisabled { color: #a6b5c9; background: transparent; border: 1px solid transparent; border-radius: 8px; text-align: left; padding: 12px 13px; font-size: 16px; }
            QPushButton#navDisabled:disabled { color: #8799b1; }
            QFrame#systemCard { background: #1a304c; border: 1px solid #294563; border-radius: 10px; }
            QLabel#statusDot { color: #4ade80; font-size:19px; }
            QLabel#statusText { color: #d8e6f7; font-size:19px; font-weight: 800; letter-spacing: .8px; }
            QLabel#systemHint { color: #91a6c0; font-size:18px; }
            QWidget#content { background: #f4f6fa; }
            QLabel#eyebrow { color: #8492a7; font-size:19px; font-weight: 800; letter-spacing: 1.2px; }
            QLabel#pageTitle { color: #15243a; font-size: 42px; font-weight: 800; }
            QLabel#pageSubtitle { color: #75839a; font-size:20px; }
            QFrame#profilePill { background: #ffffff; border: 1px solid #e5eaf1; border-radius: 12px; }
            QLabel#avatar { background: #e7efff; color: #2458a6; border-radius: 18px; min-width: 36px; max-width: 36px; min-height: 36px; max-height: 36px; font-size: 16px; font-weight: 800; qproperty-alignment: AlignCenter; }
            QLabel#profileName { color: #26364d; font-size:19px; font-weight: 700; }
            QLabel#profileRole { color: #8996a9; font-size:20px; }
            QFrame#welcome { background: #173b66; border: 0; border-radius: 13px; }
            QLabel#welcomeTitle { color: #ffffff; font-size: 25px; font-weight: 750; }
            QLabel#welcomeDesc { color: #c4d6eb; font-size:19px; }
            QLabel#readyTag { color: #c9f4dc; background: #205a55; border: 1px solid #347a70; border-radius: 10px; padding: 8px 11px; font-size:18px; font-weight: 800; }
            QLabel#sectionTitle { color: #293950; font-size:20px; font-weight: 800; }
            QLabel#sectionHint { color: #97a2b2; font-size:18px; }
            QFrame#metricCard, QFrame#panel { background: #ffffff; border: 1px solid #e5eaf1; border-radius: 12px; }
            QLabel#cardIndex { color: #a0adbd; font-size:18px; font-weight: 800; }
            QLabel#iconGreen, QLabel#iconBlue, QLabel#iconAmber { border-radius: 9px; min-width: 30px; max-width: 30px; min-height: 30px; max-height: 30px; qproperty-alignment: AlignCenter; font-size: 16px; font-weight: 800; }
            QLabel#iconGreen { color: #16835c; background: #e5f7ef; }
            QLabel#iconBlue { color: #3269bd; background: #eaf1ff; }
            QLabel#iconAmber { color: #a86b14; background: #fff4df; }
            QLabel#metricName { color: #25364c; font-size:20px; font-weight: 700; }
            QLabel#stateGreen, QLabel#stateBlue, QLabel#stateAmber { font-size:19px; font-weight: 800; }
            QLabel#stateGreen { color: #16835c; }
            QLabel#stateBlue { color: #376bb6; }
            QLabel#stateAmber { color: #a86b14; }
            QLabel#metricDetail { color: #8a97a9; font-size:18px; }
            QLabel#panelTitle { color: #25364c; font-size:20px; font-weight: 800; }
            QLabel#emptyState { color: #8b98a9; background: #f8fafc; border: 1px dashed #dce4ee; border-radius: 9px; padding: 18px; font-size:19px; }
            QLabel#infoKey { color: #8491a3; font-size:18px; }
            QLabel#infoValue { color: #34465e; font-size:18px; font-weight: 700; }
            QLabel#footer, QLabel#footerPath { color: #9aa5b4; font-size:20px; }
        """)


    def open_committal_register(self) -> None:
        from app.ui.committal_register import CommittalRegisterDialog

        dialog = CommittalRegisterDialog(self.database_path, self)
        dialog.exec_()

    def open_person_directory(self) -> None:
        from app.ui.operational_views import open_person_directory
        open_person_directory(self.database_path, self)

    def open_alerts(self) -> None:
        from app.ui.operational_views import open_alerts
        open_alerts(self.database_path, self)

    def open_audit_log(self) -> None:
        from app.ui.operational_views import open_audit_log
        open_audit_log(self.database_path, self)
