"""Release gate: migrate an actual v0.9.4 database, then verify finance and backup."""
from pathlib import Path, PurePosixPath
import os, subprocess, sys, zipfile
import pytest
from project_bim_management_system.db import connect,SCHEMA_VERSION
from project_bim_management_system.services.finance import adopt_legacy_statement,transition,summary
from project_bim_management_system.services.statements import create_statement,statement_rows
from project_bim_management_system.services.backups import create_backup,validate_backup
from project_bim_management_system.services.cost_control import capture_baseline,add_plan,add_cost,metrics

def test_actual_v094_migration_and_legacy_adoption(tmp_path):
    archive=Path(__file__).resolve().parents[2]/'releases'/'v0.9.4'/'IranSmartBIM_Office_Professional_v0.9.4.zip'
    assert archive.is_file(), 'Version 0.9.4 archive is a required migration fixture'
    old=tmp_path/'old'
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            parts=PurePosixPath(info.filename).parts
            if len(parts)<3 or parts[1]!='src' or not info.filename.endswith('.py'):continue
            dest=old.joinpath(*parts[2:])
            assert dest.resolve().is_relative_to(old.resolve())
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(info))
    db=tmp_path/'legacy.db'
    script="""
from iran_smart_bim.db import connect
from iran_smart_bim.services.statements import create_statement
import sys
c=connect(sys.argv[1])
c.execute("INSERT INTO projects(name) VALUES('Legacy')")
c.execute("INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price) VALUES(1,'X','Concrete','m3',100,100)")
c.execute("INSERT INTO project_payments(project_id,payment_date,amount) VALUES(1,'2026-01-02',1000)")
c.commit()
create_statement(c,1,1,'P1',current_quantities={1:25})
create_statement(c,1,2,'P2',current_quantities={1:25})
assert c.execute('PRAGMA user_version').fetchone()[0]==94
c.close()
"""
    subprocess.run([sys.executable,'-c',script,str(db)],env=dict(os.environ,PYTHONPATH=str(old)),cwd=tmp_path,check=True)
    c=connect(db)
    try:
        assert c.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION
        assert len(list(tmp_path.glob(f'legacy.pre-v{SCHEMA_VERSION}-*.db')))==1
        bid=capture_baseline(c,1,'baseline','2026-01-01',[])
        add_plan(c,1,bid,'2026-01-31',50)
        ids=[r[0] for r in c.execute('SELECT id FROM statements ORDER BY statement_no')]
        for i,sid in enumerate(ids,1):
            before=dict(statement_rows(c,sid)[0])
            adopt_legacy_statement(c,1,sid,f'2026-01-{i+1:02d}','reviewer',f'original statement {i}',125)
            assert dict(statement_rows(c,sid)[0])==before
            with pytest.raises(ValueError):adopt_legacy_statement(c,1,sid,'2026-01-02','R','duplicate',0)
            transition(c,1,sid,'reviewed','R');transition(c,1,sid,'approved','A')
        assert summary(c,1)['approved']==4750
        assert summary(c,1)['outstanding']==3750
        add_cost(c,1,'2026-01-31','material',4000,'INV','cost')
        m=metrics(c,1,bid,'2026-01-31')
        assert m['EV']==5000 and m['PV']==5000 and m['AC']==4000
        sid,total=create_statement(c,1,3,'P3',current_quantities={1:50},as_of='2026-02-01')
        assert total==5000 and statement_rows(c,sid)[0]['quantity_to_date']==100
        assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
        saved=create_backup(c,tmp_path/'backup.db');validate_backup(saved)
    finally:c.close()
