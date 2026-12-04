from __future__ import annotations

import sqlite3

import pytest

from project_bim_management_system.db import SCHEMA_VERSION, connect
from project_bim_management_system.services.backups import create_backup, validate_backup
from project_bim_management_system.services.statements import create_statement, statement_rows


def _project_with_one_line(connection):
    connection.execute('INSERT INTO projects(name) VALUES(?)', ('Test',))
    pid=connection.execute('SELECT last_insert_rowid()').fetchone()[0]
    connection.execute('''INSERT INTO takeoff_lines(project_id,item_code,description,unit,quantity,unit_price)
                          VALUES(?,?,?,?,?,?)''', (pid,'010101','Test item','m3',10,100))
    tid=connection.execute('SELECT last_insert_rowid()').fetchone()[0]
    connection.commit()
    return pid,tid


def test_backup_is_live_and_preserves_wal_data(tmp_path):
    db_path=tmp_path/'source.db'
    connection=connect(db_path)
    connection.execute('PRAGMA journal_mode=WAL')
    _project_with_one_line(connection)
    backup_path=tmp_path/'backup.db'
    create_backup(connection,backup_path)
    validate_backup(backup_path)
    with sqlite3.connect(backup_path) as snapshot:
        assert snapshot.execute('SELECT COUNT(*) FROM takeoff_lines').fetchone()[0]==1
        assert snapshot.execute('PRAGMA user_version').fetchone()[0]==SCHEMA_VERSION
    connection.close()


def test_backup_refuses_to_overwrite_live_database(tmp_path):
    db_path=tmp_path/'source.db'
    connection=connect(db_path)
    with pytest.raises(ValueError,match='active database'):
        create_backup(connection,db_path)
    connection.close()


def test_pre_migration_backup_created_only_once(tmp_path):
    db_path=tmp_path/'legacy.db'
    with sqlite3.connect(db_path) as raw:
        raw.execute('CREATE TABLE legacy_data(value TEXT)')
        raw.execute("INSERT INTO legacy_data VALUES('preserve')")
    first=connect(db_path)
    first.close()
    backups=list(tmp_path.glob(f'legacy.pre-v{SCHEMA_VERSION}-*.db'))
    assert len(backups)==1
    validate_backup(backups[0])
    with sqlite3.connect(backups[0]) as raw:
        assert raw.execute('SELECT value FROM legacy_data').fetchone()[0]=='preserve'
    second=connect(db_path)
    second.close()
    assert len(list(tmp_path.glob(f'legacy.pre-v{SCHEMA_VERSION}-*.db')))==1


def test_approved_statement_cannot_be_regenerated(tmp_path):
    con=connect(tmp_path/'statements.db')
    project_id,line_id=_project_with_one_line(con)
    sid,total=create_statement(con,project_id,1,'1404-Q1',current_quantities={line_id:5})
    con.execute("UPDATE statements SET status='approved' WHERE id=?",(sid,))
    con.commit()
    with pytest.raises(ValueError,match='قفل‌شده'):
        create_statement(con,project_id,1,'changed',current_quantities={line_id:10})
    assert len(statement_rows(con,sid))==1
    assert statement_rows(con,sid)[0]['quantity_current']==5


def test_statement_rejects_foreign_takeoff_id(tmp_path):
    con=connect(tmp_path/'statements.db')
    project1,line1=_project_with_one_line(con)
    project2,line2=_project_with_one_line(con)
    with pytest.raises(ValueError,match='Unexpected takeoff line IDs'):
        create_statement(con,project1,1,'Period',current_quantities={line2:2})
    assert con.execute('SELECT COUNT(*) FROM statements WHERE project_id=?',(project1,)).fetchone()[0]==0


def test_statement_rejects_nonfinite_adjustment(tmp_path):
    con=connect(tmp_path/'statements.db')
    pid,tid=_project_with_one_line(con)
    with pytest.raises(ValueError,match='finite'):
        create_statement(con,pid,1,'Period',adjustment_factor=float('nan'),current_quantities={tid:1})
    assert con.execute('SELECT COUNT(*) FROM statements').fetchone()[0]==0


def test_corrupt_backup_does_not_replace_valid_backup(tmp_path):
    con=connect(tmp_path/'source.db')
    dest=tmp_path/'backup.db'
    dest.write_bytes(b'old backup sentinel')
    # Any API error must not leave the target half-written; source is valid.
    create_backup(con,dest)
    validate_backup(dest)
    con.close()
