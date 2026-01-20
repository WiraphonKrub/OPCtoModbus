import os
import yaml

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHBoxLayout,
    QMessageBox
)
from PySide6.QtCore import Qt

from ui.delegates import (
    ModbusTypeDelegate,
    DataTypeDelegate,
    SwapDelegate
)

from app_paths import ensure_writable_file
MAPPING_FILE = str(ensure_writable_file("mapping.yaml"))



class TagMappingWindow(QDialog):

    HEADERS = [
        "Tag Name",     # PI Tag only
        "PLC",          # Modbus Slave ID (number only)
        "Modbus Type",
        "Address",
        "Data Type",
        "Swap",
        "Length"
    ]

    COL_TAG = 0
    COL_PLC = 1
    COL_MODBUS_TYPE = 2
    COL_ADDRESS = 3
    COL_DATA_TYPE = 4
    COL_SWAP = 5
    COL_LENGTH = 6

    # DataType → Register Length
    DATA_TYPE_LENGTH = {
        "BOOL": 1,
        "INT16": 1,
        "UINT16": 1,
        "INT32": 2,
        "UINT32": 2,
        "FLOAT32": 2,
        "FLOAT64": 4,
    }

    def __init__(self, parent=None, log_callback=None):
        super().__init__(parent)
        self.setWindowTitle("Tag Mapping")
        self.resize(1000, 480)

        # --- log callback (send to MainWindow log) ---
        self.log_cb = log_callback or (lambda msg: None)

        # --- internal flags to prevent recursion / int("") ---
        self._updating = False
        self._old_values = {}  # (row,col) -> old text (for change log)

        layout = QVBoxLayout(self)

        # ---------- TABLE ----------
        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        # ---------- DELEGATES ----------
        self.table.setItemDelegateForColumn(self.COL_MODBUS_TYPE, ModbusTypeDelegate())
        self.table.setItemDelegateForColumn(self.COL_DATA_TYPE, DataTypeDelegate())
        self.table.setItemDelegateForColumn(self.COL_SWAP, SwapDelegate())

        # ---------- BUTTONS ----------
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Add")
        btn_delete = QPushButton("Delete")

        btn_add.clicked.connect(self.add_row)
        btn_delete.clicked.connect(self.delete_row)

        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_delete)
        layout.addLayout(btn_layout)

        # ---------- LOAD ----------
        self.load_data()

        # ---------- SIGNALS ----------
        # remember old value before edit (audit log)
        self.table.itemPressed.connect(self._remember_old_value)
        # auto-save + log
        self.table.itemChanged.connect(self.on_item_changed)

    # ==================================================
    # LOAD/SAVE
    # ==================================================
    def load_data(self):
        self._updating = True
        self.table.blockSignals(True)
        self.table.setRowCount(0)

        if os.path.exists(MAPPING_FILE):
            with open(MAPPING_FILE, "r") as f:
                data = yaml.safe_load(f) or {}

            for tag in data.get("tags", []):
                self._add_row_internal(tag)

        self.table.blockSignals(False)
        self._updating = False

    def save_data(self):
        """
        Save immediately on every change.
        Robust against empty cells (especially right after Add).
        """
        if self._updating:
            return

        tags = []
        try:
            for r in range(self.table.rowCount()):
                tag_name = self.item_text(r, self.COL_TAG).strip()
                plc_text = self.item_text(r, self.COL_PLC).strip()
                addr_text = self.item_text(r, self.COL_ADDRESS).strip()

                # optional: ignore fully blank rows
                if tag_name == "" and plc_text == "" and addr_text == "":
                    continue

                # validate numeric fields safely
                slave_id = int(plc_text or 1)
                if not (1 <= slave_id <= 247):
                    raise ValueError(f"PLC (Slave ID) must be 1–247 at row {r+1}")

                datatype = self.item_text(r, self.COL_DATA_TYPE) or "INT16"
                default_len = self.DATA_TYPE_LENGTH.get(datatype, 1)

                address = int(addr_text or 0)
                length = int(self.item_text(r, self.COL_LENGTH) or default_len)

                tags.append({
                    "tag": tag_name,
                    "slave_id": slave_id,
                    "modbus": {
                        "type": self.item_text(r, self.COL_MODBUS_TYPE) or "holding_register",
                        "address": address,
                        "datatype": datatype,
                        "swap": self.item_text(r, self.COL_SWAP) or "NONE",
                        "length": length,
                    }
                })

            with open(MAPPING_FILE, "w") as f:
                yaml.safe_dump({"tags": tags}, f)

        except Exception as e:
            QMessageBox.critical(self, "Mapping Error", str(e))

    # ==================================================
    # AUDIT: remember old value for logging
    # ==================================================
    def _remember_old_value(self, item):
        if item is None:
            return
        self._old_values[(item.row(), item.column())] = item.text()

    # ==================================================
    # TABLE ACTIONS
    # ==================================================
    def add_row(self, tag=None):
        """
        Add button action:
        - insert row with defaults
        - save immediately
        - log
        """
        self._add_row_internal(tag or {})
        self.save_data()
        self.log_cb("📝 Mapping: Added new row (auto-saved)")

    def _add_row_internal(self, tag):
        """
        Internal safe add (blockSignals while setting all cells)
        to prevent itemChanged firing mid-creation.
        """
        self._updating = True
        self.table.blockSignals(True)

        r = self.table.rowCount()
        self.table.insertRow(r)

        tag = tag or {}
        modbus = tag.get("modbus", {})

        datatype = modbus.get("datatype", "INT16")
        length = self.DATA_TYPE_LENGTH.get(datatype, 1)

        # set all columns before releasing signals
        self.set_item(r, self.COL_TAG, tag.get("tag", ""))
        self.set_plc_item(r, tag.get("slave_id", 1))
        self.set_item(r, self.COL_MODBUS_TYPE, modbus.get("type", "holding_register"))
        self.set_item(r, self.COL_ADDRESS, modbus.get("address", 0))
        self.set_item(r, self.COL_DATA_TYPE, datatype)
        self.set_item(r, self.COL_SWAP, modbus.get("swap", "NONE"))
        self.set_length_item(r, length)

        # prime old-values cache to reduce noisy logs on first edit
        for c in range(self.table.columnCount()):
            it = self.table.item(r, c)
            if it:
                self._old_values[(r, c)] = it.text()

        self.table.blockSignals(False)
        self._updating = False

    def delete_row(self):
        rows = sorted({i.row() for i in self.table.selectedItems()}, reverse=True)
        if not rows:
            return

        for r in rows:
            self.table.removeRow(r)

        self.save_data()
        self.log_cb(f"🗑️ Mapping: Deleted {len(rows)} row(s) (auto-saved)")

    # ==================================================
    # AUTO SAVE + CHANGE LOG
    # ==================================================
    def on_item_changed(self, item):
        if self._updating or item is None:
            return

        r, c = item.row(), item.column()
        new_val = (item.text() or "").strip()
        old_val = (self._old_values.get((r, c), "") or "").strip()

        # if datatype changed -> auto update length (read-only)
        if c == self.COL_DATA_TYPE:
            datatype = new_val or "INT16"
            length = self.DATA_TYPE_LENGTH.get(datatype, 1)

            self._updating = True
            self.table.blockSignals(True)
            self.set_length_item(r, length)
            self.table.blockSignals(False)
            self._updating = False

            # update old cache for length too
            self._old_values[(r, self.COL_LENGTH)] = str(length)

        # save every change
        self.save_data()

        # log change
        header = self.HEADERS[c] if 0 <= c < len(self.HEADERS) else f"Col{c}"
        tag_name = self.item_text(r, self.COL_TAG).strip() or f"Row{r+1}"

        if old_val != new_val:
            self.log_cb(f"✏️ Mapping: {tag_name} | {header} : '{old_val}' → '{new_val}'")

        # refresh old cache
        self._old_values[(r, c)] = new_val

    # ==================================================
    # HELPERS
    # ==================================================
    def set_item(self, row, col, value):
        item = QTableWidgetItem(str(value))
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        item.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row, col, item)

    def set_plc_item(self, row, value):
        try:
            v = int(value)
        except Exception:
            v = 1
        item = QTableWidgetItem(str(v))
        item.setTextAlignment(Qt.AlignCenter)
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        self.table.setItem(row, self.COL_PLC, item)

    def set_length_item(self, row, length):
        item = QTableWidgetItem(str(length))
        item.setTextAlignment(Qt.AlignCenter)
        item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)  # read-only
        self.table.setItem(row, self.COL_LENGTH, item)

    def item_text(self, row, col):
        item = self.table.item(row, col)
        return item.text() if item and item.text() is not None else ""
