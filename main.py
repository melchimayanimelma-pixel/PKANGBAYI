import os
import sys
import traceback
from pathlib import Path


def _run_qt_self_test() -> int:
    """Verify that the frozen executable can load Qt 5 and create a Qt widget."""
    marker = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd() / "pkangbayi_qt_self_test.txt"
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide2.QtCore import qVersion
        from PySide2.QtWidgets import QApplication, QWidget

        app = QApplication([])
        widget = QWidget()
        widget.setWindowTitle("PKANGBAYI Qt self-test")
        widget.close()
        marker.write_text(f"OK Qt {qVersion()} QApplication QWidget", encoding="utf-8")
        app.quit()
        return 0
    except Exception:
        marker.write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if len(sys.argv) > 1 and sys.argv[1] == "--self-test-qt":
    raise SystemExit(_run_qt_self_test())


def main() -> int:
    from PySide2.QtCore import QStandardPaths
    from PySide2.QtWidgets import QApplication, QMessageBox
    from app.database import initialize_database
    from app.ui.login_dialog import LoginDialog
    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("PKANGBAYI")
    app.setOrganizationName("PKANGBAYI")
    data_root = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    data_root.mkdir(parents=True, exist_ok=True)
    database_path = data_root / "pkangbayi.sqlite3"
    try:
        initialize_database(database_path)
        login = LoginDialog(str(database_path))
        if login.exec_() != login.Accepted or not login.user:
            return 0
        window = MainWindow(str(database_path), current_user=login.user)
        window.show()
        return app.exec_()
    except Exception as exc:
        QMessageBox.critical(None, "Erreur de démarrage", f"Impossible de démarrer PKANGBAYI.\\n\\nDétail : {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
