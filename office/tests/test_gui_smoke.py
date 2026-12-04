"""Offscreen smoke test; skipped only when Qt isn't installed locally."""
from __future__ import annotations

import os
import pytest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
pytest.importorskip('PySide6')

from PySide6.QtWidgets import QApplication
from project_bim_management_system.ui import main_window


def test_main_window_can_start_with_fresh_database(tmp_path, monkeypatch):
    monkeypatch.setattr(main_window, 'DB_PATH', tmp_path / 'office-gui.db')
    monkeypatch.setattr(main_window, 'BUNDLED_PRICEBOOK', tmp_path / 'no-pricebook.csv')
    app = QApplication.instance() or QApplication([])
    window = main_window.MainWindow()
    try:
        assert window.windowTitle().startswith('Project BIM Management System')
        assert window.con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert window.con.execute('SELECT COUNT(*) FROM projects').fetchone()[0] == 0
    finally:
        window.close()
        window.con.close()
