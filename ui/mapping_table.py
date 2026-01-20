from PySide6.QtWidgets import QTableWidget, QTableWidgetItem

class MappingTable(QTableWidget):
    HEADERS = [
        "Name",
        "OPC Node",
        "Data Type",
        "Modbus Type",
        "Address",
        "Length"
    ]

    def __init__(self):
        super().__init__(0, len(self.HEADERS))
        self.setHorizontalHeaderLabels(self.HEADERS)
        self.setEditTriggers(QTableWidget.NoEditTriggers)

    def clear_table(self):
        self.setRowCount(0)

    def add_row(self, values):
        row = self.rowCount()
        self.insertRow(row)
        for col, value in enumerate(values):
            self.setItem(row, col, QTableWidgetItem(str(value)))
