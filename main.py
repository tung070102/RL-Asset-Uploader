import sys
from pathlib import Path
from PySide6 import QtWidgets
from app.ui.main_window import MainWindow

def main():
    script_dir = Path(__file__).resolve().parent
    sys.path.append(str(script_dir))
    QtWidgets.QApplication.setStyle("Fusion")
    app = QtWidgets.QApplication(sys.argv)
    mw = MainWindow()
    mw.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()