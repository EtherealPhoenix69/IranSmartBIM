import sqlite3
import zipfile
import pytest
from project_bim_management_system.db import connect,SCHEMA_VERSION
from project_bim_management_system.services.restore import restore_backup
from project_bim_management_system.services.excel_report import build_estimate_xlsx
from project_bim_management_system.services.reporting import pdf_report

def test_valid_restore_preserves_safety_backup(tmp_path):
    current=connect(tmp_path/'current.db'); backup=connect(tmp_path/'backup.db')
    current.execute("INSERT INTO projects(name) VALUES('current')");current.commit()
    backup.execute("INSERT INTO projects(name) VALUES('restored')");backup.commit();backup.close()
    restore_backup(current,tmp_path/'backup.db',tmp_path/'safety.db')
    assert current.execute('SELECT name FROM projects').fetchone()[0]=='restored'
    with sqlite3.connect(tmp_path/'safety.db') as safety: assert safety.execute('SELECT name FROM projects').fetchone()[0]=='current'
    bad=sqlite3.connect(tmp_path/'unrelated.db');bad.execute('CREATE TABLE unrelated(a)');bad.commit();bad.close()
    with pytest.raises(ValueError):restore_backup(current,tmp_path/'unrelated.db',tmp_path/'safety2.db')
    assert current.execute('SELECT name FROM projects').fetchone()[0]=='restored'
    assert not (tmp_path/'safety2.db').exists()

def test_refuse_newer_schema(tmp_path):
    path=tmp_path/'future.db'
    with sqlite3.connect(path) as raw:
        raw.execute(f'PRAGMA user_version={SCHEMA_VERSION+1}')
        raw.execute('CREATE TABLE dummy(x)')
    with pytest.raises(ValueError,match='newer'):connect(path)
    with sqlite3.connect(path) as raw:assert raw.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION+1

def test_export_text_is_not_excel_formula_and_pdf_preserves_neighbor(tmp_path):
    rows=[dict(item_code='=1+1',description='=2+2',unit='m',quantity=1,unit_price=5,final=5)]
    path=tmp_path/'a.xlsx';build_estimate_xlsx(path,'demo',rows,5)
    with zipfile.ZipFile(path) as z:
        assert b'<f>' not in z.read('xl/worksheets/sheet1.xml')
    png=tmp_path/'a_page_1.png';png.write_bytes(b'keep this file')
    pdf_report(tmp_path/'a.pdf','demo',rows,5)
    assert png.read_bytes()==b'keep this file'
