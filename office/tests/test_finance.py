from decimal import Decimal
import pytest
from iran_smart_bim.db import connect
from iran_smart_bim.services.finance import add_rule, transition, summary
from iran_smart_bim.services.statements import create_statement, statement_rows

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
