import sys
from pathlib import Path
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox
from app.database import initialize_database
from app.ui.main_window import MainWindow

def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PKANGBAYI")
    app.setOrganizationName("PKANGBAYI")
    data_root = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
    data_root.mkdir(parents=True, exist_ok=True)
    database_path = data_root / "pkangbayi.sqlite3"
    try:
        initialize_database(database_path)
    except Exception as exc:
        QMessageBox.critical(None, "Erreur d'initialisation", f"Impossible de préparer la base locale.\n\nDétail : {exc}")
        return 1
    window = MainWindow(str(database_path))
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
