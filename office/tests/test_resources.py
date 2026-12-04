import pytest
from project_bim_management_system.db import connect
from project_bim_management_system.services.resources import save_resource,set_recipe_line,calculate_recipe,apply_recipe
from project_bim_management_system.services.statements import create_statement,statement_rows

def test_recipe_and_price_snapshot():
    c=connect(':memory:')
    c.execute("INSERT INTO projects(name) VALUES('P')")
    c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','Concrete','m3',10,100)")
    c.commit()
    sid,_=create_statement(c,1,1,'P1',current_quantities={1:5})
    material=save_resource(c,1,'M','Material','material','kg',100,'test source')
    labor=save_resource(c,1,'L','Labor','labor','hour',200,'test source')
    set_recipe_line(c,1,1,material,3,10)
    set_recipe_line(c,1,1,labor,2,0)
    assert calculate_recipe(c,1,1)['unit_price']==730
    apply_recipe(c,1,1)
    assert c.execute('SELECT unit_price FROM takeoff_lines').fetchone()[0]==730
    assert statement_rows(c,sid)[0]['unit_price']==100
    save_resource(c,1,'M','Material','material','kg',200,'new source')
    assert calculate_recipe(c,1,1)['unit_price']==1060
    assert c.execute('SELECT unit_price FROM applied_analyses').fetchone()[0]=='730'
    with pytest.raises(ValueError): save_resource(c,1,'M','Material','material','m3',200,'new')
    c.execute("INSERT INTO projects(name) VALUES('Other')"); c.commit()
    foreign=save_resource(c,2,'X','Other','other','kg',10,'test')
    with pytest.raises(ValueError): set_recipe_line(c,1,1,foreign,1)
    c.execute('UPDATE takeoff_lines SET waste_pct=5'); c.commit()
    with pytest.raises(ValueError,match='duplication'): apply_recipe(c,1,1)
