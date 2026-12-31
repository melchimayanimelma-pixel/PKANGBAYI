from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import mimetypes
from PySide2.QtCore import QDate, Qt
from PySide2.QtGui import QKeySequence
from PySide2.QtWidgets import QScrollArea, QFrame, QShortcut, QFileDialog, QInputDialog, QTableWidget, QTableWidgetItem
from PySide2.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QLineEdit,QComboBox,QDateEdit,QPushButton,QDialogButtonBox,QMessageBox,QWidget
from app.database import open_database
from app.database.connection import new_id
from app.services.person_registration import register_person_and_file
from app.services.secure_document_storage import SecureDocumentStorage
from app.ui.operational_views import DataListDialog

class FacilityDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent); self.setWindowTitle('Nouvel établissement'); self.resize(600,420); self.setMinimumSize(480,320); self.setSizeGripEnabled(True)
        form=QFormLayout(self); self.name=QLineEdit(); self.kind=QComboBox(); self.kind.addItems(['prison centrale','prison provinciale','maison d’arrêt','autre']); self.province=QLineEdit(); self.commune=QLineEdit()
        form.addRow('Nom officiel *',self.name); form.addRow('Type *',self.kind); form.addRow('Province',self.province); form.addRow('Ville / commune',self.commune)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)

class PersonRegistrationDialog(QDialog):
    def __init__(self,path,parent=None):
        super().__init__(parent); self.path=path; self.current_user=getattr(parent,'current_user',None); self.setWindowTitle('Nouveau dossier individuel'); self.resize(760,800); self.setMinimumSize(560,420); self.setSizeGripEnabled(True)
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
            register_person_and_file(db,facility_id=self.facility.currentData(),family_name=self.family.text(),given_names=self.given.text(),other_names=self.other.text(),aliases=self.alias.text(),date_of_birth=birth,date_of_birth_precision=precision,place_of_birth=self.birthplace.text(),sex_as_recorded=sex,nationality=self.nationality.text(),occupation=self.occupation.text(),usual_residence=self.residence.text(),origin_commune=self.origin.text(),file_reference=self.file_ref.text(),opened_at=self.opened.date().toString('yyyy-MM-dd'),reason=self.reason.text(),actor_id=(self.current_user or {}).get('id'))
        except Exception as exc: QMessageBox.critical(self,'Enregistrement impossible',str(exc)); return
        finally: db.close()
        QMessageBox.information(self,'Dossier créé','La fiche et le dossier pénal sont enregistrés. La personne n’est pas encore inscrite au registre d’écrou.'); self.accept()


class PersonDocumentsDialog(QDialog):
    def __init__(self, database_path, person_id, actor_id, parent=None):
        super().__init__(parent)
        self.path, self.person_id, self.actor_id = database_path, person_id, actor_id
        self.storage = SecureDocumentStorage(Path(database_path).parent / "pkangbayi_documents")
        self.setWindowTitle("PKANGBAYI — Pièces du dossier individuel")
        self.resize(1050, 680)
        self.setMinimumSize(760, 500)
        root = QVBoxLayout(self)
        title = QLabel("Documents et pièces justificatives")
        title.setStyleSheet("font-size:26px;font-weight:800;color:#173b66;")
        note = QLabel("Les pièces sont chiffrées sur le disque. L'export crée volontairement une copie déchiffrée à l'emplacement que vous choisissez.")
        note.setWordWrap(True)
        note.setStyleSheet("font-size:15px;color:#7a531b;background:#fff4df;padding:10px;border-radius:7px;")
        root.addWidget(title)
        root.addWidget(note)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["CATÉGORIE", "NOM DU FICHIER", "DATE DE RÉCEPTION", "VÉRIFICATION"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setColumnWidth(0, 190)
        self.table.setColumnWidth(2, 170)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(42)
        root.addWidget(self.table, 1)
        actions = QHBoxLayout()
        upload = QPushButton("＋ Ajouter une pièce")
        export = QPushButton("Exporter une copie")
        verify = QPushButton("Vérifier la pièce sélectionnée")
        close = QPushButton("Fermer")
        upload.clicked.connect(self.upload_document)
        export.clicked.connect(self.export_document)
        verify.clicked.connect(self.verify_document)
        close.clicked.connect(self.accept)
        db = open_database(self.path)
        try:
            from app.services.security import user_permissions
            verify.setVisible("document.verify" in user_permissions(db, self.actor_id))
        except Exception:
            verify.setVisible(False)
        finally:
            db.close()
        actions.addWidget(upload)
        actions.addWidget(export)
        actions.addWidget(verify)
        actions.addStretch()
        actions.addWidget(close)
        root.addLayout(actions)
        self.setStyleSheet("QDialog{background:#f4f6fa;font-family:'Segoe UI';} QTableWidget{background:white;font-size:16px;gridline-color:#e8edf3;} QHeaderView::section{background:#eaf0f7;padding:10px;font-size:13px;font-weight:700;} QPushButton{padding:10px 16px;font-size:15px;}")
        self.reload()

    def reload(self):
        db = open_database(self.path)
        try:
            rows = db.execute(
                """SELECT id, document_category, original_filename, received_at, verification_status
                   FROM documents WHERE owner_entity_type='person' AND owner_entity_id=?
                   ORDER BY uploaded_at DESC""", (self.person_id,)
            ).fetchall()
        finally:
            db.close()
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [row["document_category"], row["original_filename"], row["received_at"], row["verification_status"]]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value or "—"))
                if col == 0:
                    item.setData(Qt.UserRole, row["id"])
                self.table.setItem(index, col, item)

    def verify_document(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez une pièce à vérifier.")
            return
        document_id = self.table.item(row, 0).data(Qt.UserRole)
        decision, ok = QInputDialog.getItem(self, "Contrôle documentaire", "Résultat du contrôle :", ["verified", "rejected"], 0, False)
        if not ok:
            return
        reason, ok = QInputDialog.getText(self, "Motif du contrôle", "Motif et référence du contrôle :")
        if not ok or not reason.strip():
            QMessageBox.warning(self, "Motif obligatoire", "Le contrôle doit être justifié.")
            return
        from app.services.title_workflow import verify_document
        db = open_database(self.path)
        try:
            verify_document(db, document_id=document_id, actor_id=self.actor_id,
                            decision=decision, reason=reason.strip(),
                            now=datetime.now(timezone.utc).isoformat())
        except Exception as exc:
            QMessageBox.critical(self, "Vérification impossible", str(exc))
            return
        finally:
            db.close()
        self.reload()
        QMessageBox.information(self, "Contrôle enregistré", "Le résultat du contrôle documentaire a été enregistré.")

    def upload_document(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une pièce du dossier", "", "Documents (*.pdf *.jpg *.jpeg *.png *.doc *.docx *.odt *.txt);;Tous les fichiers (*)")
        if not path:
            return
        category, ok = QInputDialog.getItem(self, "Catégorie", "Type de pièce :", [
            "Pièce d'identité", "Titre de détention", "Décision judiciaire",
            "Acte de procédure", "Autre pièce administrative"
        ], 0, False)
        if not ok:
            return
        reason, ok = QInputDialog.getText(self, "Motif de dépôt", "Motif d'enregistrement de la pièce :")
        if not ok or not reason.strip():
            QMessageBox.warning(self, "Motif obligatoire", "Saisissez le motif de dépôt pour assurer la traçabilité.")
            return
        try:
            content = Path(path).read_bytes()
            now = datetime.now(timezone.utc).isoformat()
            db = open_database(self.path)
            try:
                self.storage.store(
                    db, actor_id=self.actor_id, person_id=self.person_id, category=category,
                    original_filename=Path(path).name, content=content,
                    mime_type=mimetypes.guess_type(path)[0], received_at=now,
                    document_date=None, reason=reason.strip(), now=now
                )
            finally:
                db.close()
            self.reload()
            QMessageBox.information(self, "Pièce enregistrée", "La pièce a été chiffrée et ajoutée au dossier individuel.")
        except Exception as exc:
            QMessageBox.critical(self, "Ajout impossible", str(exc))

    def export_document(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Sélection requise", "Sélectionnez une pièce à exporter.")
            return
        item = self.table.item(row, 0)
        document_id = item.data(Qt.UserRole)
        db = open_database(self.path)
        try:
            filename, mime_type, content = self.storage.open(db, actor_id=self.actor_id, document_id=document_id)
        except Exception as exc:
            QMessageBox.critical(self, "Ouverture impossible", str(exc))
            return
        finally:
            db.close()
        destination, _ = QFileDialog.getSaveFileName(self, "Exporter une copie déchiffrée", filename, "Tous les fichiers (*)")
        if not destination:
            return
        try:
            Path(destination).write_bytes(content)
            QMessageBox.information(self, "Export terminé", "Une copie déchiffrée a été enregistrée à l'emplacement choisi. Protégez cette copie comme un document confidentiel.")
        except Exception as exc:
            QMessageBox.critical(self, "Export impossible", str(exc))


class PersonDirectoryDialog(DataListDialog):
    def __init__(self,path,parent=None,current_user=None):
        self.path=path; self.current_user=current_user or getattr(parent,'current_user',None); self.reload_rows(); super().__init__(path,'Personnes détenues et dossiers individuels','Répertoire des fiches enregistrées. Une fiche sans admission est clairement identifiée.', ['Nom','Postnom','Prénom(s)','Naissance','Sexe','Nationalité','Référence dossier','Établissement','Statut','ID INTERNE'],self.rows,parent)
        self.table.setColumnHidden(9, True)
        add=QPushButton('＋  Nouveau dossier individuel'); add.clicked.connect(self.add_person); self.layout().insertWidget(3,add)
        docs=QPushButton('▤  Documents du dossier sélectionné'); docs.clicked.connect(self.open_documents); self.layout().insertWidget(4,docs)
    def reload_rows(self):
        db=open_database(self.path)
        try:
            rows=db.execute('''SELECT p.family_name,p.other_names,p.given_names,p.date_of_birth,p.sex_as_recorded,p.nationality,pf.local_file_reference,f.official_name,CASE WHEN EXISTS(SELECT 1 FROM committal_records c WHERE c.person_id=p.id AND c.status IN ('registered','corrected')) THEN 'Inscrit au registre' ELSE 'Dossier ouvert — admission non enregistrée' END,p.id FROM persons p LEFT JOIN penal_files pf ON pf.person_id=p.id AND pf.file_state='active' LEFT JOIN facilities f ON f.id=pf.facility_id ORDER BY p.family_name,p.given_names''').fetchall(); self.rows=[tuple(r) for r in rows]
        finally: db.close()
    def open_documents(self):
        row=self.table.currentRow()
        if row < 0:
            QMessageBox.information(self,'Sélection requise','Sélectionnez d’abord un dossier individuel.')
            return
        if not self.current_user:
            QMessageBox.warning(self,'Session requise','La session du greffier est introuvable.')
            return
        person_id=self.table.item(row,9).text()
        PersonDocumentsDialog(self.path,person_id,self.current_user['id'],self).exec_()
    def add_person(self):
        if PersonRegistrationDialog(self.path,self).exec_()==QDialog.Accepted:
            self.reload_rows(); self._all_rows=[tuple('' if v is None else str(v) for v in r) for r in self.rows]; self._populate()

def open_person_directory(database_path,parent=None,current_user=None): PersonDirectoryDialog(database_path,parent,current_user).exec_()
