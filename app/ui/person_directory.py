from __future__ import annotations
from datetime import datetime, timezone
from PySide2.QtCore import QDate, Qt
from PySide2.QtGui import QKeySequence
from PySide2.QtWidgets import QScrollArea, QFrame, QShortcut
from PySide2.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QComboBox,QDateEdit,QPushButton,QDialogButtonBox,QMessageBox,QWidget
from app.database import open_database
from app.database.connection import new_id
from app.services.person_registration import register_person_and_file
from app.ui.operational_views import DataListDialog

class FacilityDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent); self.setWindowTitle('Nouvel établissement'); self.resize(600,420); self.setMinimumSize(480,320); self.setSizeGripEnabled(True)
        form=QFormLayout(self); self.name=QLineEdit(); self.kind=QComboBox(); self.kind.addItems(['prison centrale','prison provinciale','maison d’arrêt','autre']); self.province=QLineEdit(); self.commune=QLineEdit()
        form.addRow('Nom officiel *',self.name); form.addRow('Type *',self.kind); form.addRow('Province',self.province); form.addRow('Ville / commune',self.commune)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)

class PersonRegistrationDialog(QDialog):
    def __init__(self,path,parent=None):
        super().__init__(parent); self.path=path; self.setWindowTitle('Nouveau dossier individuel'); self.resize(760,800); self.setMinimumSize(560,420); self.setSizeGripEnabled(True)
        root=QVBoxLayout(self); heading=QLabel('Créer un dossier individuel'); heading.setStyleSheet('font-size:30px;font-weight:800;color:#173b66;'); root.addWidget(heading)
        warning=QLabel('Cette opération crée une fiche d’identité et un dossier pénal. Elle ne vaut PAS admission au registre d’écrou : un titre légal vérifié reste nécessaire.'); warning.setWordWrap(True); warning.setStyleSheet('font-size:17px;color:#8a5414;background:#fff4df;padding:12px;border-radius:8px;'); root.addWidget(warning)
        form=QFormLayout(); form.setSpacing(9)
        self.family=QLineEdit(); self.given=QLineEdit(); self.other=QLineEdit(); self.alias=QLineEdit(); self.birth=QDateEdit(QDate.currentDate()); self.birth.setCalendarPopup(True); self.birth.setDisplayFormat('dd/MM/yyyy')
        self.birth_mode=QComboBox(); self.birth_mode.addItem('Inconnue','unknown'); self.birth_mode.addItem('Exacte','exact'); self.birth_mode.addItem('Estimée','estimated'); self.birth.setEnabled(False); self.birth_mode.currentIndexChanged.connect(lambda:self.birth.setEnabled(self.birth_mode.currentData()=='exact'))
        self.birthplace=QLineEdit(); self.sex=QComboBox(); self.sex.addItems(['Non précisé','Masculin','Féminin']); self.nationality=QLineEdit('Congolaise (RDC)'); self.occupation=QLineEdit(); self.residence=QLineEdit(); self.origin=QLineEdit()
        self.facility=QComboBox(); self.file_ref=QLineEdit(); self.file_ref.setPlaceholderText('Ex. DP-2026-0001'); self.opened=QDateEdit(QDate.currentDate()); self.opened.setCalendarPopup(True); self.opened.setDisplayFormat('dd/MM/yyyy'); self.reason=QLineEdit(); self.reason.setPlaceholderText('Motif de création du dossier')
        for label,widget in [('Nom *',self.family),('Prénom(s)',self.given),('Postnom',self.other),('Alias / surnoms',self.alias),('Précision date naissance',self.birth_mode),('Date de naissance',self.birth),('Lieu de naissance',self.birthplace),('Sexe',self.sex),('Nationalité',self.nationality),('Profession',self.occupation),('Résidence',self.residence),('Commune d’origine',self.origin),('Établissement *',self.facility),('Référence dossier *',self.file_ref),('Date ouverture *',self.opened),('Motif *',self.reason)]: form.addRow(label,widget)
        form_widget=QWidget(); form_widget.setLayout(form); scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame); scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded); scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded); scroll.setWidget(form_widget); root.addWidget(scroll,1); actions=QHBoxLayout(); addfacility=QPushButton('Configurer établissement'); addfacility.clicked.connect(self.add_facility); actions.addWidget(addfacility); actions.addStretch(); buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.button(QDialogButtonBox.Save).setText('Enregistrer le dossier'); buttons.accepted.connect(self.save); buttons.rejected.connect(self.reject); actions.addWidget(buttons); root.addLayout(actions)
        self.setStyleSheet("QDialog{background:#f4f6fa;font-family:'Segoe UI';} QLabel{font-size:17px;color:#26364d;} QLineEdit,QComboBox,QDateEdit{background:white;border:1px solid #ccd6e3;border-radius:7px;padding:8px;min-height:34px;font-size:17px;} QPushButton{padding:9px 14px;font-size:17px;}")
        self.load_facilities()
        self.save_shortcut=QShortcut(QKeySequence.Save,self); self.save_shortcut.activated.connect(self.save)
        self.cancel_shortcut=QShortcut(QKeySequence.Cancel,self); self.cancel_shortcut.activated.connect(self.reject)
    def load_facilities(self):
        self.facility.clear(); db=open_database(self.path)
        try: rows=db.execute('SELECT id,official_name FROM facilities WHERE active=1 ORDER BY official_name').fetchall()
        finally: db.close()
        for row in rows:self.facility.addItem(row['official_name'],row['id'])
    def add_facility(self):
        dlg=FacilityDialog(self)
        if dlg.exec_()!=QDialog.Accepted:return
        if not dlg.name.text().strip(): QMessageBox.warning(self,'Nom requis','Saisis le nom officiel.'); return
        db=open_database(self.path)
        try: db.execute('INSERT INTO facilities(id,official_name,facility_type,province,commune,created_at) VALUES(?,?,?,?,?,?)',(new_id(),dlg.name.text().strip(),dlg.kind.currentText(),dlg.province.text().strip(),dlg.commune.text().strip(),datetime.now(timezone.utc).isoformat()))
        finally: db.close()
        self.load_facilities()
    def save(self):
        if self.facility.currentData() is None: QMessageBox.warning(self,'Établissement requis','Configure d’abord l’établissement.'); return
        precision=self.birth_mode.currentData(); birth=self.birth.date().toString('yyyy-MM-dd') if precision=='exact' else None; sex=self.sex.currentText() if self.sex.currentIndex() else ''
        db=open_database(self.path)
        try:
            register_person_and_file(db,facility_id=self.facility.currentData(),family_name=self.family.text(),given_names=self.given.text(),other_names=self.other.text(),aliases=self.alias.text(),date_of_birth=birth,date_of_birth_precision=precision,place_of_birth=self.birthplace.text(),sex_as_recorded=sex,nationality=self.nationality.text(),occupation=self.occupation.text(),usual_residence=self.residence.text(),origin_commune=self.origin.text(),file_reference=self.file_ref.text(),opened_at=self.opened.date().toString('yyyy-MM-dd'),reason=self.reason.text())
        except Exception as exc: QMessageBox.critical(self,'Enregistrement impossible',str(exc)); return
        finally: db.close()
        QMessageBox.information(self,'Dossier créé','La fiche et le dossier pénal sont enregistrés. La personne n’est pas encore inscrite au registre d’écrou.'); self.accept()

class PersonDirectoryDialog(DataListDialog):
    def __init__(self,path,parent=None):
        self.path=path; self.reload_rows(); super().__init__(path,'Personnes détenues et dossiers individuels','Répertoire des fiches enregistrées. Une fiche sans admission est clairement identifiée.', ['Nom','Postnom','Prénom(s)','Naissance','Sexe','Nationalité','Référence dossier','Établissement','Statut'],self.rows,parent)
        add=QPushButton('＋  Nouveau dossier individuel'); add.clicked.connect(self.add_person); self.layout().insertWidget(3,add)
    def reload_rows(self):
        db=open_database(self.path)
        try:
            rows=db.execute('''SELECT p.family_name,p.other_names,p.given_names,p.date_of_birth,p.sex_as_recorded,p.nationality,pf.local_file_reference,f.official_name,CASE WHEN EXISTS(SELECT 1 FROM committal_records c WHERE c.person_id=p.id AND c.status IN ('registered','corrected')) THEN 'Inscrit au registre' ELSE 'Dossier ouvert — admission non enregistrée' END FROM persons p LEFT JOIN penal_files pf ON pf.person_id=p.id AND pf.file_state='active' LEFT JOIN facilities f ON f.id=pf.facility_id ORDER BY p.family_name,p.given_names''').fetchall(); self.rows=[tuple(r) for r in rows]
        finally: db.close()
    def add_person(self):
        if PersonRegistrationDialog(self.path,self).exec_()==QDialog.Accepted:
            self.reload_rows(); self._all_rows=[tuple('' if v is None else str(v) for v in r) for r in self.rows]; self._populate()

def open_person_directory(database_path,parent=None): PersonDirectoryDialog(database_path,parent).exec_()
