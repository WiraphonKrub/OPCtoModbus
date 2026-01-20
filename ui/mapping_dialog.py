from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel
from ui.mapping_table import MappingTable
import yaml

class MappingDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Tag Mapping")
        self.resize(700, 400)

        layout = QVBoxLayout()

        self.table = MappingTable()
        layout.addWidget(QLabel("OPC ↔ Modbus Mapping"))
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.load_mapping()

    def load_mapping(self):
        try:
            with open("mapping.yaml") as f:
                tags = yaml.safe_load(f)["tags"]
            self.table.load_mapping(tags)
        except Exception as e:
            print("Mapping load error:", e)
