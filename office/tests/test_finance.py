from decimal import Decimal
import pytest
from project_bim_management_system.db import connect
from project_bim_management_system.services.finance import add_rule, transition, summary
from project_bim_management_system.services.statements import create_statement, statement_rows

def setup():
    c=connect(':memory:')
    c.execute("INSERT INTO projects(name) VALUES('test')")
    c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','item','m3',100,100)")
    c.commit()
    return c

def test_rules_expiry_scope_and_approval():
    c=setup()
    add_rule(c,1,'retention',5,'gross','half_up','interim','2026-01-01',None,'contract A')
    add_rule(c,1,'expired',80,'gross','down','all','2025-01-01','2025-12-31','contract B')
    add_rule(c,1,'final only',90,'gross','down','final','2026-01-01',None,'contract C')
    sid,_=create_statement(c,1,1,'P1',0.10,current_quantities={1:55},as_of='2026-01-01',adjustment_source='test index')
    f=c.execute('SELECT * FROM statement_finance').fetchone()
    assert Decimal(f['net'])==Decimal('5747')
    assert summary(c,1)['approved']==0
    with pytest.raises(ValueError): transition(c,1,sid,'approved','engineer')
    transition(c,1,sid,'reviewed','engineer')
    transition(c,1,sid,'approved','manager')
    c.execute("INSERT INTO project_payments(project_id,payment_date,amount) VALUES(1,'2026-01-02',1000)")
    c.commit()
    assert summary(c,1)['outstanding']==Decimal('4747')
    assert c.execute('SELECT COUNT(*) FROM statement_audit').fetchone()[0]==2
    with pytest.raises(ValueError): create_statement(c,1,1,'P1',current_quantities={1:2})

def test_adjustment_source_and_rollback():
    c=setup()
    with pytest.raises(ValueError,match='source'): create_statement(c,1,1,'P1',0.1,current_quantities={1:1})
    add_rule(c,1,'A',80,'gross','half_up','all','2026-01-01',None,'contract A')
    add_rule(c,1,'B',80,'gross','half_up','all','2026-01-01',None,'contract A')
    with pytest.raises(ValueError,match='exceed'): create_statement(c,1,1,'P1',current_quantities={1:1},as_of='2026-01-01')
    assert c.execute('SELECT COUNT(*) FROM statements').fetchone()[0]==0

def test_repricing_does_not_rewrite_previous_amount():
    c=setup()
    create_statement(c,1,1,'P1',current_quantities={1:50})
    c.execute('UPDATE takeoff_lines SET unit_price=200 WHERE id=1'); c.commit()
    sid,_=create_statement(c,1,2,'P2',current_quantities={1:50})
    row=statement_rows(c,sid)[0]
    assert row['amount_previous']==5000
    assert row['amount_to_date']==15000

def test_five_floor_regression_and_snapshots():
    c=connect(':memory:')
    c.execute("INSERT INTO projects(name) VALUES('Five-floor regression')")
    rows=[('080106',420,20162000,0,1),('070102',55000,414000,2,1),
          ('050501',2600,7384000,0,0),('100101',900,6751000,1.5,0),
          ('110205',3000,5700000,3,1),('180202',7000,787500,2,0),
          ('200121',1200,3544000,4,1),('220115',600,7201000,3,1)]
    for code,q,p,w,t in rows:
        c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price,waste_pct,transport_pct) VALUES(1,?,'demo','unit',?,?,?,?)",(code,q,p,w,t))
    c.commit()
    coef=[dict(kind='percent',basis='direct',value=10,sequence=10),dict(kind='percent',basis='direct',value=3,sequence=20)]
    totals=[]
    for no,fraction in enumerate((0.55,0.25,0.20),1):
        sid,total=create_statement(c,1,no,str(no),coefficients=coef,current_quantities={i:row[1]*fraction for i,row in enumerate(rows,1)})
        totals.append(total)
        transition(c,1,sid,'reviewed','reviewer'); transition(c,1,sid,'approved','approver')
    assert sum(totals)==pytest.approx(101671876995.7,abs=0.01,rel=0)
    assert abs(summary(c,1)['approved']-Decimal('101671876995.7'))<=Decimal('2')

def test_rule_expiry_and_financial_exports(tmp_path):
    from project_bim_management_system.services.finance import expire_rule
    from project_bim_management_system.services.reporting import pdf_report
    from project_bim_management_system.services.excel_report import build_estimate_xlsx
    c=setup()
    add_rule(c,1,'fee',10,'gross','half_up','all','2026-01-01',None,'contract')
    sid,_=create_statement(c,1,1,'P1',current_quantities={1:5},as_of='2026-01-01')
    expire_rule(c,1,1,'2026-01-01')
    assert c.execute('SELECT deductions FROM statement_finance WHERE statement_id=?',(sid,)).fetchone()[0]=='50'
    sid2,_=create_statement(c,1,2,'P2',current_quantities={1:5},as_of='2026-01-02')
    assert c.execute('SELECT deductions FROM statement_finance WHERE statement_id=?',(sid2,)).fetchone()[0]=='0'
    pdf_report(tmp_path/'finance.pdf','demo',[],0,finance=summary(c,1))
    build_estimate_xlsx(tmp_path/'finance.xlsx','demo',[],0,finance=summary(c,1))
    assert (tmp_path/'finance.pdf').stat().st_size>1000
    assert (tmp_path/'finance.xlsx').stat().st_size>1000
