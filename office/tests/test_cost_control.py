import pytest
from project_bim_management_system.db import connect
from project_bim_management_system.services.cost_control import capture_baseline,add_plan,add_cost,metrics
from project_bim_management_system.services.statements import create_statement
from project_bim_management_system.services.finance import transition

def test_baseline_ev_actuals_and_cash_are_independent():
    c=connect(':memory:')
    c.execute("INSERT INTO projects(name) VALUES('P')")
    c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','item','m3',100,100)")
    c.commit()
    bid=capture_baseline(c,1,'B','2026-01-01',[])
    add_plan(c,1,bid,'2026-01-31',60)
    with pytest.raises(ValueError):add_plan(c,1,bid,'2026-02-01',50)
    c.execute('UPDATE takeoff_lines SET unit_price=200');c.commit()
    sid,_=create_statement(c,1,1,'P1',current_quantities={1:50},as_of='2026-01-31')
    assert metrics(c,1,bid,'2026-01-31')['EV']==0
    transition(c,1,sid,'reviewed','R');transition(c,1,sid,'approved','A')
    c.execute("INSERT INTO project_payments(project_id,payment_date,amount) VALUES(1,'2026-01-31',7000)");c.commit()
    assert metrics(c,1,bid,'2026-01-31')['AC'] is None
    add_cost(c,1,'2026-01-31','material',4000,'INV1','material cost')
    m=metrics(c,1,bid,'2026-01-31')
    assert m['BAC']==10000 and m['PV']==6000 and m['EV']==5000 and m['AC']==4000
    assert m['CV']==1000 and m['SV']==-1000 and float(m['CPI'])==1.25
    assert metrics(c,1,bid,'2026-01-30')['PV'] is None
