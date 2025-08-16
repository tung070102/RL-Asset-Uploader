from PySide6 import QtWidgets, QtCore
from pathlib import Path
from typing import List, Dict, Set

class BackupSelectionDialog(QtWidgets.QDialog):
    def __init__(self, candidates: Dict[str, List[Path]], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Files for Backup")
        self.setModal(True)
        
        layout = QtWidgets.QVBoxLayout()
        
        # Create groups for each file type
        for ext, files in candidates.items():
            if not files:
                continue
                
            group = QtWidgets.QGroupBox(f"{ext} Files")
            group_layout = QtWidgets.QVBoxLayout()
            
            for file in files:
                cb = QtWidgets.QCheckBox(file.name)
                cb.setProperty("file_path", file)
                group_layout.addWidget(cb)
                
            group.setLayout(group_layout)
            layout.addWidget(group)
            
        # Buttons
        btn_layout = QtWidgets.QHBoxLayout()
        select_all = QtWidgets.QPushButton("Select All")
        select_all.clicked.connect(self.select_all_clicked)
        btn_layout.addWidget(select_all)
        
        select_none = QtWidgets.QPushButton("Select None")
        select_none.clicked.connect(self.select_none_clicked)
        btn_layout.addWidget(select_none)
        
        buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel,
            QtCore.Qt.Horizontal, self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        btn_layout.addWidget(buttons)
        
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def select_all_clicked(self):
        for cb in self.findChildren(QtWidgets.QCheckBox):
            cb.setChecked(True)
            
    def select_none_clicked(self):
        for cb in self.findChildren(QtWidgets.QCheckBox):
            cb.setChecked(False)
            
    def get_selected_files(self) -> Set[Path]:
        selected = set()
        for cb in self.findChildren(QtWidgets.QCheckBox):
            if cb.isChecked():
                selected.add(cb.property("file_path"))
        return selected