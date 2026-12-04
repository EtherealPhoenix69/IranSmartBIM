"""Consistent SQLite backups and integrity checks for live project databases."""
from __future__ import annotations

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def verify_integrity(connection: sqlite3.Connection) -> None:
    """Raise an error rather than accepting a damaged backup."""
    results = [row[0] for row in connection.execute("PRAGMA integrity_check").fetchall()]
    if results != ["ok"]:
        raise sqlite3.DatabaseError("SQLite integrity check failed: " + "; ".join(map(str, results)))


def create_backup(connection: sqlite3.Connection, destination: str | Path, *, source_path: str | Path | None = None) -> Path:
    """Take an online snapshot to a temporary SQLite file, then atomically replace destination.

    This is safe with SQLite WAL and active connections. A failed operation does not
    destroy an older destination. The source must not equal the destination.
    """
    target = Path(destination).expanduser().resolve()
    if source_path is not None and Path(source_path).expanduser().resolve() == target:
        raise ValueError("Backup destination cannot overwrite the active database")
    row = connection.execute("PRAGMA database_list").fetchall()
    main_paths = [Path(rec[2]).resolve() for rec in row if rec[1] == "main" and rec[2]]
    if target in main_paths:
        raise ValueError("Backup destination cannot overwrite the active database")
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".project-bim-management-system-backup-", suffix=".db", dir=str(target.parent))
    os.close(handle)
    try:
        with closing(sqlite3.connect(temporary)) as backup:
            connection.backup(backup)
            verify_integrity(backup)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return target


def validate_backup(file_path: str | Path) -> None:
    """Verify a SQLite backup without modifying it."""
    uri = Path(file_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        verify_integrity(connection)
