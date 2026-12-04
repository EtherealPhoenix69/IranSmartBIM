import os
import sys
import tempfile
from pathlib import Path

def smoke_test():
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PySide6.QtWidgets import QApplication
    from .ui import main_window
    with tempfile.TemporaryDirectory(prefix='project-bim-management-system-exe-test-') as directory:
        main_window.DB_PATH=Path(directory)/'smoke.db'
        if not main_window.BUNDLED_PRICEBOOK.is_file():
            raise RuntimeError('Bundled pricebook missing')
        app=QApplication.instance() or QApplication(['Project BIM Management System smoke'])
        window=main_window.MainWindow()
        try:
            assert window.con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert window.con.execute('SELECT COUNT(*) FROM price_items').fetchone()[0]>=1500
            app.processEvents()
        finally:
            window.close();window.con.close()
    return 0

def main():
    if '--smoke-test' in sys.argv:
        return smoke_test()
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFont,QIcon
    from .ui.main_window import MainWindow,QSS,BUNDLE_ROOT
    app=QApplication(sys.argv)
    app.setApplicationName('Project BIM Management System')
    app.setOrganizationName('Project BIM Management System')
    app.setLayoutDirection(Qt.RightToLeft)
    app.setFont(QFont('Segoe UI',10))
    icon=BUNDLE_ROOT/'assets'/'ProjectBIMManagementSystem.ico'
    if icon.exists():app.setWindowIcon(QIcon(str(icon)))
    app.setStyleSheet(QSS)
    w=MainWindow();w.show()
    return app.exec()

if __name__=='__main__': sys.exit(main())
