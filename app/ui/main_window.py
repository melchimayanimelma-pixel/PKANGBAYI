from __future__ import annotations

from datetime import date, timedelta
from PySide2.QtCore import Qt
from PySide2.QtGui import QKeySequence
from PySide2.QtWidgets import QScrollArea, QShortcut
from PySide2.QtWidgets import (QApplication,QFrame,QHBoxLayout,QLabel,QMainWindow,QPushButton,QSizePolicy,QTableWidget,QTableWidgetItem,QHeaderView,QVBoxLayout,QWidget)
from app.database import open_database

class MainWindow(QMainWindow):
    """Interface de travail PKANGBAYI : tableau de bord connecté aux données locales."""
    def __init__(self,database_path:str,current_user:dict|None=None)->None:
        super().__init__(); self.database_path=database_path; self.current_user=current_user or {}
        self.setWindowTitle('PKANGBAYI | Administration pénitentiaire'); self.resize(1380,850); self.setMinimumSize(980,620)
        root=QWidget(); root.setObjectName('root'); shell=QHBoxLayout(root); shell.setContentsMargins(0,0,0,0); shell.setSpacing(0)
        sidebar=QFrame(); sidebar.setObjectName('sidebar'); sidebar.setFixedWidth(270); side=QVBoxLayout(sidebar); side.setContentsMargins(18,24,18,20); side.setSpacing(7)
        brandrow=QHBoxLayout(); mark=QLabel('P'); mark.setObjectName('brandMark'); brandbox=QVBoxLayout(); brand=QLabel('PKANGBAYI'); brand.setObjectName('brand'); sub=QLabel('ADMINISTRATION PÉNITENTIAIRE'); sub.setObjectName('brandSub'); brandbox.addWidget(brand); brandbox.addWidget(sub); brandrow.addWidget(mark); brandrow.addLayout(brandbox); side.addLayout(brandrow); side.addSpacing(28)
        caption=QLabel('ESPACE DE TRAVAIL'); caption.setObjectName('navCaption'); side.addWidget(caption)
        nav=[('⌂','Tableau de bord'),('▤',"Registre d'écrou"),('♙','Personnes détenues'),('▣','Dossiers pénaux'),('⚖','Titres de détention'),('▧','Documents'),('⇄','Mouvements / incidents / archives'),('◷','Échéances et alertes'),('≡','Journal de traçabilité'),('▥','Rapports du greffe')]
        handlers={"Registre d'écrou":self.open_committal_register,"Personnes détenues":self.open_person_directory,"Dossiers pénaux":self.open_penal_files,"Titres de détention":self.open_titles,"Documents":self.open_documents,"Mouvements / incidents / archives":self.open_greffe_operations,"Échéances et alertes":self.open_alerts,"Journal de traçabilité":self.open_audit_log,"Rapports du greffe":self.open_reports}
        self.nav_buttons={}
        for glyph,label in nav:
            b=QPushButton(f'{glyph}     {label}'); b.setObjectName('navActive' if label=='Tableau de bord' else 'navButton'); b.setMinimumHeight(47); b.setCursor(Qt.PointingHandCursor if label=='Tableau de bord' or label in handlers else Qt.ArrowCursor); b.setEnabled(label=='Tableau de bord' or label in handlers)
            if label in handlers:b.clicked.connect(handlers[label])
            self.nav_buttons[label]=b; side.addWidget(b)
        side.addSpacing(18); other=QLabel('ADMINISTRATION'); other.setObjectName('navCaption'); side.addWidget(other)
        self.accounts_button=QPushButton('♙     Comptes du greffe'); self.accounts_button.setObjectName('navButton'); self.accounts_button.setMinimumHeight(47); self.accounts_button.clicked.connect(self.open_account_management); side.addWidget(self.accounts_button)
        db_access=open_database(self.database_path)
        try:
            from app.services.security import user_permissions
            permissions=user_permissions(db_access,self.current_user.get('id',''))
            self.accounts_button.setVisible('users.manage' in permissions)
            self.reports_button=self.nav_buttons['Rapports du greffe']; self.reports_button.setVisible('reports.view' in permissions)
            self.import_button=QPushButton('⇧     Importer Excel / Access'); self.import_button.setObjectName('navButton'); self.import_button.setMinimumHeight(47); self.import_button.setVisible('person.register' in permissions); self.import_button.clicked.connect(self.open_data_import); side.addWidget(self.import_button)
            self.import_history_button=QPushButton('▤     Historique importations'); self.import_history_button.setObjectName('navButton'); self.import_history_button.setMinimumHeight(47); self.import_history_button.setVisible('person.register' in permissions); self.import_history_button.clicked.connect(self.open_import_history); side.addWidget(self.import_history_button)
            self.judicial_import_button=QPushButton('⚖     Importer affaires judiciaires'); self.judicial_import_button.setObjectName('navButton'); self.judicial_import_button.setMinimumHeight(47); self.judicial_import_button.setVisible('judicial_case.import' in permissions); self.judicial_import_button.clicked.connect(self.open_judicial_case_import); side.addWidget(self.judicial_import_button)
            self.backup_button=QPushButton('▣     Sauvegardes USB'); self.backup_button.setObjectName('navButton'); self.backup_button.setMinimumHeight(47); self.backup_button.setVisible('settings.manage' in permissions); self.backup_button.clicked.connect(self.open_backup_restore); side.addWidget(self.backup_button)
            self.settings_button=QPushButton('⚙     Paramètres'); self.settings_button.setObjectName('navButton'); self.settings_button.setMinimumHeight(47); self.settings_button.setVisible('settings.manage' in permissions); self.settings_button.clicked.connect(self.open_settings); side.addWidget(self.settings_button)
        except Exception:
            self.accounts_button.setVisible(False)
        finally:
            db_access.close()
        side.addStretch()
        offline=QFrame(); offline.setObjectName('offlineCard'); ol=QVBoxLayout(offline); ol.setContentsMargins(14,13,14,13); row=QHBoxLayout(); dot=QLabel('●'); dot.setObjectName('onlineDot'); txt=QLabel('FONCTIONNEMENT HORS LIGNE'); txt.setObjectName('offlineTitle'); row.addWidget(dot); row.addWidget(txt); row.addStretch(); ol.addLayout(row); hint=QLabel('Les informations restent stockées sur cet ordinateur.'); hint.setObjectName('offlineHint'); hint.setWordWrap(True); ol.addWidget(hint); side.addWidget(offline)
        content=QWidget(); content.setObjectName('content'); body=QVBoxLayout(content); body.setContentsMargins(30,24,30,20); body.setSpacing(15)
        top=QHBoxLayout(); left=QVBoxLayout(); crumb=QLabel('PKANGBAYI   /   ESPACE DE TRAVAIL'); crumb.setObjectName('eyebrow'); title=QLabel('Tableau de bord'); title.setObjectName('pageTitle'); desc=QLabel('Situation générale de l’établissement pénitentiaire.'); desc.setObjectName('pageSubtitle'); left.addWidget(crumb); left.addWidget(title); left.addWidget(desc); top.addLayout(left); top.addStretch()
        profile=QFrame(); profile.setObjectName('profile'); pl=QHBoxLayout(profile); pl.setContentsMargins(13,9,16,9); avatar=QLabel('A'); avatar.setObjectName('avatar'); names=QVBoxLayout(); nm=QLabel(self.current_user.get('display_name','Utilisateur')); nm.setObjectName('profileName'); role=QLabel('@'+self.current_user.get('username','local')+' • Session authentifiée'); role.setObjectName('profileRole'); names.addWidget(nm); names.addWidget(role); pl.addWidget(avatar); pl.addLayout(names); top.addWidget(profile,0,Qt.AlignTop); body.addLayout(top)
        banner=QFrame(); banner.setObjectName('banner'); bl=QHBoxLayout(banner); bl.setContentsMargins(22,16,22,16); btxt=QVBoxLayout(); bt=QLabel('Bienvenue dans PKANGBAYI'); bt.setObjectName('bannerTitle'); bd=QLabel('Suivez les dossiers, les admissions et les échéances depuis un espace de travail unique.'); bd.setObjectName('bannerDesc'); bd.setWordWrap(True); btxt.addWidget(bt); btxt.addWidget(bd); bl.addLayout(btxt,1); tag=QLabel('●  100 % HORS LIGNE'); tag.setObjectName('bannerTag'); bl.addWidget(tag,0,Qt.AlignVCenter); body.addWidget(banner)
        sectionrow=QHBoxLayout(); section=QLabel('INDICATEURS DE L’ÉTABLISSEMENT'); section.setObjectName('sectionTitle'); sectionrow.addWidget(section); sectionrow.addStretch(); self.updated=QLabel('Données locales'); self.updated.setObjectName('muted'); sectionrow.addWidget(self.updated); body.addLayout(sectionrow)
        metrics=QHBoxLayout(); metrics.setSpacing(12); self.metric_values=[]
        for idx,(label,subtext,color) in enumerate([('Personnes actuellement détenues','Inscriptions actives au registre','#176b55'),('Admissions du jour','Entrées enregistrées aujourd’hui','#285eb4'),('Dossiers individuels','Fiches d’identité enregistrées','#6b55a3'),('Échéances à examiner','Titres confirmés arrivant à échéance sous 30 jours','#a66a16')]):
            card=QFrame(); card.setObjectName('metricCard'); card.setMinimumHeight(142); cl=QVBoxLayout(card); cl.setContentsMargins(17,15,17,14); topmetric=QHBoxLayout(); num=QLabel(f'0{idx+1}'); num.setObjectName('metricIndex'); topmetric.addWidget(num); topmetric.addStretch(); dotlabel=QLabel('●'); dotlabel.setStyleSheet(f'color:{color};font-size:17px;'); topmetric.addWidget(dotlabel); cl.addLayout(topmetric); value=QLabel('—'); value.setObjectName('metricValue'); self.metric_values.append(value); name=QLabel(label); name.setObjectName('metricName'); detail=QLabel(subtext); detail.setObjectName('metricDetail'); detail.setWordWrap(True); cl.addWidget(value); cl.addWidget(name); cl.addWidget(detail); metrics.addWidget(card,1)
        body.addLayout(metrics)
        lower=QHBoxLayout(); lower.setSpacing(13)
        activity=QFrame(); activity.setObjectName('panel'); al=QVBoxLayout(activity); al.setContentsMargins(18,16,18,16); at=QHBoxLayout(); atitle=QLabel('Activité récente'); atitle.setObjectName('panelTitle'); at.addWidget(atitle); at.addStretch(); self.activity_count=QLabel('6 dernières opérations'); self.activity_count.setObjectName('muted'); at.addWidget(self.activity_count); al.addLayout(at)
        self.activity_table=QTableWidget(0,4); self.activity_table.setHorizontalHeaderLabels(['DATE / HEURE','OPÉRATION','DOSSIER','MOTIF']); self.activity_table.verticalHeader().setVisible(False); self.activity_table.setEditTriggers(QTableWidget.NoEditTriggers); self.activity_table.setSelectionBehavior(QTableWidget.SelectRows); self.activity_table.setAlternatingRowColors(True); self.activity_table.verticalHeader().setDefaultSectionSize(39); self.activity_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); self.activity_table.setMinimumHeight(260); al.addWidget(self.activity_table); lower.addWidget(activity,3)
        right=QVBoxLayout(); quick=QFrame(); quick.setObjectName('panel'); ql=QVBoxLayout(quick); ql.setContentsMargins(17,16,17,16); qt=QLabel('Accès rapide'); qt.setObjectName('panelTitle'); ql.addWidget(qt)
        for label,fn in [('＋  Ouvrir un dossier individuel',self.open_person_directory),('▤  Consulter le registre d’écrou',self.open_committal_register),('◷  Examiner les échéances',self.open_alerts)]:
            btn=QPushButton(label); btn.setObjectName('quickButton'); btn.setMinimumHeight(44); btn.setCursor(Qt.PointingHandCursor); btn.clicked.connect(fn); ql.addWidget(btn)
        lower.addWidget(quick,2); body.addLayout(lower,1)
        footer=QHBoxLayout(); foot=QLabel('PKANGBAYI  •  Système local de gestion pénitentiaire'); foot.setObjectName('footer'); path=QLabel('Base locale : '+database_path); path.setObjectName('footerPath'); path.setTextInteractionFlags(Qt.TextSelectableByMouse); footer.addWidget(foot); footer.addStretch(); footer.addWidget(path); body.addLayout(footer)
        sidebar_scroll=QScrollArea(); sidebar_scroll.setWidgetResizable(True); sidebar_scroll.setFrameShape(QFrame.NoFrame); sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); sidebar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); sidebar_scroll.setFixedWidth(270); sidebar_scroll.setWidget(sidebar); content_scroll=QScrollArea(); content_scroll.setWidgetResizable(True); content_scroll.setFrameShape(QFrame.NoFrame); content_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); content_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded); content_scroll.setWidget(content); shell.addWidget(sidebar_scroll); shell.addWidget(content_scroll,1); self.setCentralWidget(root); self.apply_style(); self.refresh_dashboard(); self.refresh_shortcut=QShortcut(QKeySequence.Refresh,self); self.refresh_shortcut.activated.connect(self.refresh_dashboard)
    def apply_style(self):
        self.setStyleSheet('''
        QWidget#root{background:#f3f6fb;color:#17263d;font-family:'Segoe UI';font-size:15px} QFrame#sidebar{background:#101f35} QLabel#brandMark{background:#2f6fed;color:white;border-radius:10px;min-width:39px;max-width:39px;min-height:39px;max-height:39px;font-size:25px;font-weight:800;qproperty-alignment:AlignCenter} QLabel#brand{color:#fff;font-size:22px;font-weight:800;letter-spacing:1px} QLabel#brandSub{color:#91a6c1;font-size:12px;font-weight:700;letter-spacing:.6px} QLabel#navCaption{color:#7188a6;font-size:13px;font-weight:800;letter-spacing:1.4px;padding:5px 8px} QPushButton#navActive{color:white;background:#254b78;border:1px solid #35618f;border-radius:8px;text-align:left;padding:10px 12px;font-size:15px;font-weight:700} QPushButton#navButton{color:#aebed2;background:transparent;border:1px solid transparent;border-radius:8px;text-align:left;padding:10px 12px;font-size:15px} QPushButton#navButton:disabled{color:#71839b} QPushButton#navButton:enabled:hover{background:#1a304b;color:white} QFrame#offlineCard{background:#1a304b;border:1px solid #294664;border-radius:10px} QLabel#onlineDot{color:#4ade80;font-size:13px} QLabel#offlineTitle{color:#dce9f7;font-size:12px;font-weight:800} QLabel#offlineHint{color:#91a6c1;font-size:13px} QWidget#content{background:#f3f6fb} QLabel#eyebrow{color:#8494aa;font-size:13px;font-weight:800;letter-spacing:1.1px} QLabel#pageTitle{color:#15263e;font-size:34px;font-weight:800} QLabel#pageSubtitle{color:#77869c;font-size:15px} QFrame#profile{background:white;border:1px solid #e1e8f1;border-radius:11px} QLabel#avatar{background:#e8efff;color:#2458a6;border-radius:18px;min-width:36px;max-width:36px;min-height:36px;max-height:36px;font-size:15px;font-weight:800;qproperty-alignment:AlignCenter} QLabel#profileName{color:#26364d;font-size:14px;font-weight:700} QLabel#profileRole{color:#8a98aa;font-size:12px} QFrame#banner{background:#183d68;border-radius:12px} QLabel#bannerTitle{color:white;font-size:22px;font-weight:800} QLabel#bannerDesc{color:#c5d7ec;font-size:14px} QLabel#bannerTag{color:#d2f5e3;background:#205c55;border:1px solid #347a70;border-radius:8px;padding:9px 12px;font-size:12px;font-weight:800} QLabel#sectionTitle{color:#30435c;font-size:14px;font-weight:800;letter-spacing:.5px} QLabel#muted{color:#93a0b1;font-size:12px} QFrame#metricCard,QFrame#panel{background:white;border:1px solid #e2e8f0;border-radius:11px} QLabel#metricIndex{color:#a0adbd;font-size:12px;font-weight:800} QLabel#metricValue{color:#172c49;font-size:30px;font-weight:800} QLabel#metricName{color:#31435b;font-size:14px;font-weight:700} QLabel#metricDetail{color:#8997a9;font-size:12px} QLabel#panelTitle{color:#283a52;font-size:17px;font-weight:800} QTableWidget{background:white;alternate-background-color:#f7f9fc;border:0;gridline-color:#edf1f6;font-size:13px} QHeaderView::section{background:#edf2f8;color:#60718a;padding:9px;border:0;font-size:11px;font-weight:800} QPushButton#quickButton{background:#f7f9fc;color:#24466f;border:1px solid #e0e7f0;border-radius:7px;text-align:left;padding:9px 12px;font-size:13px;font-weight:700} QPushButton#quickButton:hover{background:#edf4ff;border-color:#bfd2ee} QLabel#footer,QLabel#footerPath{color:#9aa6b5;font-size:11px}''')
    def refresh_dashboard(self):
        values=[0,0,0,0]; activities=[]; today=date.today().isoformat(); limit=(date.today()+timedelta(days=30)).isoformat(); db=open_database(self.database_path)
        try:
            values[0]=db.execute("SELECT COUNT(*) FROM committal_records WHERE status IN ('registered','corrected')").fetchone()[0]
            values[1]=db.execute("SELECT COUNT(*) FROM committal_records WHERE status IN ('registered','corrected') AND substr(admitted_at,1,10)=?",(today,)).fetchone()[0]
            values[2]=db.execute('SELECT COUNT(*) FROM persons').fetchone()[0]
            values[3]=db.execute("SELECT COUNT(*) FROM detention_titles WHERE title_status='confirmed' AND valid_until IS NOT NULL AND valid_until>=? AND valid_until<=?",(today,limit)).fetchone()[0]
            activities=db.execute("SELECT occurred_at_utc, action, entity_type, COALESCE(entity_id, '') AS entity_id, COALESCE(reason, '') AS reason FROM audit_events ORDER BY occurred_at_utc DESC, rowid DESC LIMIT 6").fetchall()
        except Exception:
            activities=[]
        finally: db.close()
        for label,value in zip(self.metric_values,values):label.setText(f'{value:,}'.replace(',',' '))
        self.activity_table.setRowCount(len(activities))
        for i,row in enumerate(activities):
            stamp=(row['occurred_at_utc'] or '').replace('T',' ')[:16]; vals=[stamp,row['action'],row['entity_type']+' '+str(row['entity_id'])[:12],row['reason']]
            for j,val in enumerate(vals):self.activity_table.setItem(i,j,QTableWidgetItem(str(val or '—')))
        if not activities:
            self.activity_table.setRowCount(1); item=QTableWidgetItem('Aucune opération tracée pour le moment.'); item.setTextAlignment(Qt.AlignCenter); self.activity_table.setItem(0,0,item); self.activity_table.setSpan(0,0,1,4)
    def open_committal_register(self):
        from app.ui.committal_register import CommittalRegisterDialog
        CommittalRegisterDialog(self.database_path,self).exec_()
    def open_person_directory(self):
        from app.ui.person_directory import open_person_directory
        open_person_directory(self.database_path,self,self.current_user)
    def open_greffe_operations(self):
        from app.ui.greffe_operations_dialog import open_greffe_operations
        open_greffe_operations(self.database_path, self.current_user, self)

    def open_alerts(self):
        from app.ui.operational_views import open_alerts
        open_alerts(self.database_path,self)
    def open_audit_log(self):
        from app.ui.operational_views import open_audit_log
        open_audit_log(self.database_path,self)
    def open_account_management(self):
        from app.ui.account_management import AccountManagementDialog
        AccountManagementDialog(self.database_path,self.current_user,self).exec_()
    def open_data_import(self):
        from app.ui.data_import_dialog import DataImportDialog
        dialog=DataImportDialog(self.database_path,self.current_user,self)
        if dialog.exec_():
            self.refresh_dashboard()
    def open_import_history(self):
        from app.ui.operational_views import open_import_history
        open_import_history(self.database_path,self,self.current_user)
    def open_judicial_case_import(self):
        from app.ui.judicial_case_import_dialog import JudicialCaseImportDialog
        dialog=JudicialCaseImportDialog(self.database_path,self.current_user,self)
        if dialog.exec_():
            self.refresh_dashboard()
    def open_backup_restore(self):
        from app.ui.backup_restore_dialog import BackupRestoreDialog
        dialog=BackupRestoreDialog(self.database_path,self)
        if dialog.exec_():
            self.refresh_dashboard()
    def open_titles(self):
        from app.ui.title_management import TitleManagementDialog
        TitleManagementDialog(self.database_path,self.current_user,self).exec_()
    def open_settings(self):
        from app.ui.facility_settings import FacilitySettingsDialog
        FacilitySettingsDialog(self.database_path,self.current_user["id"],self).exec_()
    def open_penal_files(self):
        from app.ui.operational_views import open_penal_files
        open_penal_files(self.database_path,self,self.current_user)
    def open_documents(self):
        from app.ui.operational_views import open_documents
        open_documents(self.database_path,self,self.current_user)

    def open_reports(self):
        from app.ui.reports_dialog import open_reports
        open_reports(self.database_path, self.current_user, self)
