"""Restore a validated application database with a safety snapshot."""
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
import sqlite3

from .backups import create_backup,verify_integrity

def restore_backup(con,source,safety_backup):
    # Local import prevents a circular dependency with db.connect.
    from ..db import SCHEMA_VERSION,connect
    source=Path(source).expanduser().resolve()
    safety_backup=Path(safety_backup).expanduser().resolve()
    active=[Path(row[2]).resolve() for row in con.execute("PRAGMA database_list") if row[1]=="main" and row[2]]
    if source in active or safety_backup in active or source==safety_backup:
        raise ValueError("Source, safety backup and active database must be different")
    if con.in_transaction:
        raise ValueError("Finish the current database transaction before restoring")
    if safety_backup.exists(): raise ValueError("Safety backup destination already exists")
    required={"projects":{"id","name"},"takeoff_lines":{"id","project_id","item_code","quantity","unit_price"},
              "price_lists":{"id","year","discipline"},"statements":{"id","project_id","statement_no"},
              "statement_lines":{"id","statement_id","quantity_current"}}
    with TemporaryDirectory(prefix="project-bim-management-system-restore-") as directory:
        staged=Path(directory)/"candidate.db"
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as raw:
            raw.execute("PRAGMA trusted_schema=OFF")
            verify_integrity(raw)
            if raw.execute("PRAGMA user_version").fetchone()[0]>SCHEMA_VERSION:
                raise ValueError("Backup is from a newer application version")
            if raw.execute("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").fetchone():
                raise ValueError("Unexpected triggers or views in backup")
            for table,cols in required.items():
                present={r[1] for r in raw.execute(f"PRAGMA table_info({table})")}
                if not cols<=present: raise ValueError("Not a compatible Project BIM Management System database")
            with closing(sqlite3.connect(staged)) as candidate: raw.backup(candidate)
        with closing(connect(staged)) as prepared:
            verify_integrity(prepared)
            if prepared.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Backup has broken foreign keys")
            create_backup(con,safety_backup)
            prepared.backup(con)
            verify_integrity(con)
            if con.execute("PRAGMA foreign_key_check").fetchone():
                raise sqlite3.DatabaseError("Restored database failed foreign-key validation")
    return safety_backup
