from PySide6 import QtWidgets, QtCore
from pathlib import Path
from typing import List, Dict, Set
from app.ui.backup_file_selection import BackupSelectionDialog

from app.services.scanner import scan_files
from app.services.config_loader import load_config
from app.services.uploader import Uploader

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("RL Asset Uploader")
        self.resize(1000, 650)

        self.cfg = load_config(str(Path.cwd() / "config.json"))
        self.uploader = Uploader(self.cfg)

        self.root_label = QtWidgets.QLabel("Root Folder: (not selected)")
        self.btn_browse = QtWidgets.QPushButton("Choose Root Folder")
        self.asset_label = QtWidgets.QLabel("Asset Name*")
        self.asset_input = QtWidgets.QLineEdit()
        self.asset_input.setPlaceholderText("PickleJuice")

        self.asset_type_label = QtWidgets.QLabel("Asset Type")
        self.asset_type_combo = QtWidgets.QComboBox()
        self.asset_type_combo.addItems(["Wheel", "CarBody", "CarSkin"])

        self.body_type_label = QtWidgets.QLabel("Body Type (CarBody)")
        self.body_type_combo = QtWidgets.QComboBox()
        self.body_type_combo.addItems(["SUV", "Sportscar"])
        self.body_type_label.setEnabled(False)
        self.body_type_combo.setEnabled(False)

        self.body_name_label = QtWidgets.QLabel("Body Name (CarSkin)")
        self.body_name_input = QtWidgets.QLineEdit()
        self.body_name_input.setPlaceholderText("Pickle")
        self.body_name_label.setEnabled(False)
        self.body_name_input.setEnabled(False)

        self.btn_query = QtWidgets.QPushButton("Query Files")
        self.btn_upload_depot = QtWidgets.QPushButton("Upload to Depot")
        self.btn_upload_server = QtWidgets.QPushButton("Upload to Server")
        self.btn_upload_depot.setEnabled(False)
        self.btn_upload_server.setEnabled(False)

        self.table = QtWidgets.QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Select", "File Path"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)

        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Logs...")

        top_bar = QtWidgets.QHBoxLayout()
        top_bar.addWidget(self.root_label, 1)
        top_bar.addWidget(self.btn_browse, 0)

        form = QtWidgets.QGridLayout()
        form.addWidget(self.asset_label, 0, 0)
        form.addWidget(self.asset_input, 0, 1)
        form.addWidget(self.asset_type_label, 1, 0)
        form.addWidget(self.asset_type_combo, 1, 1)
        form.addWidget(self.body_type_label, 2, 0)
        form.addWidget(self.body_type_combo, 2, 1)
        form.addWidget(self.body_name_label, 3, 0)
        form.addWidget(self.body_name_input, 3, 1)

        btns = QtWidgets.QHBoxLayout()
        btns.addWidget(self.btn_query)
        btns.addStretch(1)
        btns.addWidget(self.btn_upload_depot)
        btns.addWidget(self.btn_upload_server)

        central = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(central)
        v.addLayout(top_bar)
        v.addLayout(form)
        v.addWidget(self.table, 1)
        v.addLayout(btns)
        v.addWidget(self.log, 1)
        self.setCentralWidget(central)

        self.root_folder = None
        self.matches: List[Path] = []

        self.btn_browse.clicked.connect(self.choose_root)
        self.asset_type_combo.currentTextChanged.connect(self.on_asset_type_change)
        self.btn_query.clicked.connect(self.on_query)
        self.btn_upload_depot.clicked.connect(lambda: self.on_upload(target="depot"))
        self.btn_upload_server.clicked.connect(lambda: self.on_upload(target="server"))

    def log_msg(self, msg: str):
        self.log.appendPlainText(msg)

    def choose_root(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Root Folder", str(Path.home()))
        if folder:
            self.root_folder = folder
            self.root_label.setText(f"Root Folder: {folder}")
            self.log_msg(f"Selected root: {folder}")

    def on_asset_type_change(self, text: str):
        is_carbody = text == "CarBody"
        is_carskin = text == "CarSkin"
        self.body_type_label.setEnabled(is_carbody)
        self.body_type_combo.setEnabled(is_carbody)
        self.body_name_label.setEnabled(is_carskin)
        self.body_name_input.setEnabled(is_carskin)

    def clear_table(self):
        self.table.setRowCount(0)

    def populate_table(self, paths: List[Path]):
        self.clear_table()
        self.table.setRowCount(len(paths))
        for i, p in enumerate(paths):
            chk = QtWidgets.QTableWidgetItem()
            chk.setCheckState(QtCore.Qt.Checked)
            chk.setFlags(chk.flags() | QtCore.Qt.ItemIsUserCheckable | QtCore.Qt.ItemIsEnabled)
            self.table.setItem(i, 0, chk)
            self.table.setItem(i, 1, QtWidgets.QTableWidgetItem(str(p)))

    def get_selected_files(self) -> List[Path]:
        selected: List[Path] = []
        for row in range(self.table.rowCount()):
            chk = self.table.item(row, 0)
            path_item = self.table.item(row, 1)
            if chk and chk.checkState() == QtCore.Qt.Checked and path_item:
                selected.append(Path(path_item.text()))
        return selected

    def on_query(self):
        if not self.root_folder:
            QtWidgets.QMessageBox.warning(self, "Missing Root", "Please choose a root folder first.")
            return
        asset = self.asset_input.text().strip()
        if not asset:
            QtWidgets.QMessageBox.warning(self, "Missing Asset", "Please enter an asset name.")
            return

        self.log_msg(f"Scanning for asset '{asset}' in {self.root_folder} ...")
        self.matches = scan_files(self.root_folder, asset, self.cfg.extensions)
        self.populate_table(self.matches)
        self.log_msg(f"Found {len(self.matches)} file(s).")
        self.btn_upload_depot.setEnabled(bool(self.matches))
        self.btn_upload_server.setEnabled(bool(self.matches))

    def _validate_input(self):
        if not self.root_folder:
            QtWidgets.QMessageBox.warning(self, "Missing Root", "Please choose a root folder first.")
            return False
        asset = self.asset_input.text().strip()
        if not asset:
            QtWidgets.QMessageBox.warning(self, "Missing Asset", "Please enter an asset name.")
            return False
        return True

    def _get_files(self):
        return self.get_selected_files()

    def on_upload(self, target: str):
        if not self._validate_input():
            return
            
        asset_type = self.asset_type_combo.currentText()
        asset = self.asset_input.text()
        body_type = self.body_type_combo.currentText() if asset_type == "CarBody" else ""
        body_name = self.body_name_input.text() if asset_type == "CarSkin" else ""
        
        files = self._get_files()
        if not files:
            QtWidgets.QMessageBox.warning(self, "Warning", "No files selected!")
            return
            
        # Get backup candidates
        candidates = self.uploader.get_backup_candidates(files, asset)
        
        # Show backup selection dialog if uploading to server
        backup_files = set()
        if target == "server":
            dialog = BackupSelectionDialog(candidates, self)
            if dialog.exec_() == QtWidgets.QDialog.Accepted:
                backup_files = dialog.get_selected_files()
            else:
                return  # User cancelled
                
        # Copy files with backup
        copied, errors = self.uploader.copy_files_with_backup(
            files, backup_files, target, asset_type, asset, body_type, body_name
        )
        
        # Show results
        if errors:
            QtWidgets.QMessageBox.warning(
                self, "Errors", 
                f"Copied {copied} files with {len(errors)} errors:\n" + "\n".join(errors)
            )
        else:
            QtWidgets.QMessageBox.information(
                self, "Success", 
                f"Successfully copied {copied} files!"
            )
