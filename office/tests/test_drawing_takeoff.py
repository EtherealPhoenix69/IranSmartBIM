import sqlite3
import pytest
from project_bim_management_system.db import connect
from project_bim_management_system.services.drawing_takeoff import Measurement,preview,apply_measurement

def test_dxf_polygon_and_audited_import(tmp_path):
    import ezdxf
    doc=ezdxf.new(); m=doc.modelspace(); m.add_lwpolyline([(0,0),(3000,0),(3000,4000),(0,4000)],close=True)
    path=tmp_path/'plan.dxf'; doc.saveas(path)
    digest,rows=preview(path)
    area=next(r for r in rows if r.metric=='area')
    assert area.value==12000000
    con=connect(':memory:')
    con.execute("INSERT INTO projects(name) VALUES('P')")
    con.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','area','m2',0,1)")
    con.commit()
    assert apply_measurement(con,1,1,path,digest,area,'0.000001','m2')==12
    with pytest.raises(sqlite3.IntegrityError): apply_measurement(con,1,1,path,digest,area,'0.000001','m2')
    assert con.execute('SELECT quantity FROM takeoff_lines').fetchone()[0]==12
    with pytest.raises(ValueError): apply_measurement(con,1,1,path,digest,rows[0],1,'m')

def test_pdf_vector_rectangle(tmp_path):
    from reportlab.pdfgen.canvas import Canvas
    path=tmp_path/'vector.pdf'; c=Canvas(str(path))
    c.translate(10,20); c.scale(2,2); c.rect(0,0,30,40); c.save()
    _,rows=preview(path)
    assert any(r.metric=='area' and r.value==pytest.approx(4800) for r in rows)

def test_ifc_explicit_quantities(tmp_path):
    ifc=pytest.importorskip('ifcopenshell')
    model=ifc.file(schema='IFC4')
    wall=model.create_entity('IfcWall',GlobalId=ifc.guid.new(),Name='Wall')
    quantity=model.create_entity('IfcQuantityLength',Name='Length',LengthValue=5.)
    qset=model.create_entity('IfcElementQuantity',GlobalId=ifc.guid.new(),Name='Qto_WallBaseQuantities',Quantities=[quantity])
    model.create_entity('IfcRelDefinesByProperties',GlobalId=ifc.guid.new(),RelatedObjects=[wall],RelatingPropertyDefinition=qset)
    path=tmp_path/'quantity.ifc'; model.write(str(path))
    _,rows=preview(path)
    assert any(r.metric=='length' and r.value==5 for r in rows)
