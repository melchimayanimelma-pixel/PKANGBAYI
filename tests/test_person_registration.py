import pytest
from app.database import initialize_database,open_database
from app.database.connection import new_id
from app.services.person_registration import register_person_and_file,PersonRegistrationError

def setup_db(tmp_path):
 p=tmp_path/'test.sqlite3'; initialize_database(p); db=open_database(p); fid=new_id(); db.execute('INSERT INTO facilities(id,official_name,facility_type,created_at) VALUES(?,?,?,?)',(fid,'Établissement test','prison centrale','2026-12-26')); return db,fid

def test_register_person_and_penal_file_without_admission(tmp_path):
 db,fid=setup_db(tmp_path)
 pid,pf=register_person_and_file(db,facility_id=fid,family_name='MUKENDI',given_names='Jean',file_reference='DP-001',opened_at='2026-12-26',reason='Ouverture initiale')
 assert db.execute('SELECT family_name FROM persons WHERE id=?',(pid,)).fetchone()[0]=='MUKENDI'
 assert db.execute('SELECT person_id FROM penal_files WHERE id=?',(pf,)).fetchone()[0]==pid
 assert db.execute('SELECT COUNT(*) FROM committal_records').fetchone()[0]==0
 assert db.execute('SELECT action FROM audit_events WHERE entity_id=?',(pid,)).fetchone()[0]=='person.register'
 db.close()

def test_rejects_missing_name_and_rolls_back(tmp_path):
 db,fid=setup_db(tmp_path)
 with pytest.raises(PersonRegistrationError): register_person_and_file(db,facility_id=fid,family_name=' ',file_reference='DP-1',opened_at='2026-12-26',reason='test')
 assert db.execute('SELECT COUNT(*) FROM persons').fetchone()[0]==0
 db.close()

def test_duplicate_file_reference_rolls_back_person(tmp_path):
 db,fid=setup_db(tmp_path); args=dict(facility_id=fid,family_name='KABUYA',file_reference='DP-1',opened_at='2026-12-26',reason='test')
 register_person_and_file(db,**args)
 with pytest.raises(Exception): register_person_and_file(db,**args)
 assert db.execute('SELECT COUNT(*) FROM persons').fetchone()[0]==1
 db.close()
