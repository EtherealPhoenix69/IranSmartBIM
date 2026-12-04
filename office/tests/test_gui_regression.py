"""Regression tests for project context and approved-work dashboard."""
import pytest
pytest.importorskip('PySide6')
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from project_bim_management_system.ui import main_window
from project_bim_management_system.services.statements import create_statement
from project_bim_management_system.services.finance import transition

@pytest.fixture
def window(tmp_path,monkeypatch):
    monkeypatch.setattr(main_window,'DB_PATH',tmp_path/'gui.db')
    monkeypatch.setattr(main_window,'BUNDLED_PRICEBOOK',tmp_path/'missing.csv')
    app=QApplication.instance() or QApplication([])
    w=main_window.MainWindow()
    try: yield w
    finally: w.close(); w.con.close()

def test_approved_work_and_project_reset(window):
    w=window; c=w.con
    c.execute("INSERT INTO projects(name,contract_amount) VALUES('A',10000)")
    c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','Concrete','m3',100,100)")
    c.commit()
    sid,_=create_statement(c,1,1,'first',current_quantities={1:25})
    w.load_pricebook_meta()
    assert w.metrics[4].text()=='0.0%'
    transition(c,1,sid,'reviewed','R'); transition(c,1,sid,'approved','A')
    w.refresh_finance(); w.apply_project_summary()
    assert w.metrics[4].text()=='25.0%'
    assert w.metrics[3].text()=='2,500 ریال'
    assert w.certified_summary.text()
    w.new_project()
    assert w.certified_summary.text()=='' and w.tkt.rowCount()==0 and w.st.rowCount()==0
    assert w.current_statement_rows()==(None,[])

def test_statement_selection_is_preserved_and_scoped(window):
    w=window; c=w.con
    c.execute("INSERT INTO projects(name) VALUES('A'),('B')")
    c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','Concrete','m3',100,100)")
    c.commit()
    a,_=create_statement(c,1,1,'first',current_quantities={1:25})
    b,_=create_statement(c,1,2,'second',current_quantities={1:25})
    w.load_pricebook_meta(); w.project_combo.setCurrentIndex(w.project_combo.findData(1))
    w.refresh_statements(preferred_id=a)
    assert w.current_statement_rows()[0]==a
    w.refresh_statements()
    assert w.current_statement_rows()[0]==a
    w.project_id=2
    assert w.current_statement_rows()==(None,[])
    w.load_project()
    assert w.statement_archive.rowCount()==0
