from PySide6.QtWidgets import QStyledItemDelegate, QComboBox


# ==================================================
# Base ComboBox Delegate
# ==================================================
class BaseComboDelegate(QStyledItemDelegate):
    VALUES = []

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.addItems(self.VALUES)
        combo.setEditable(False)
        combo.setInsertPolicy(QComboBox.NoInsert)
        return combo

    def setEditorData(self, editor, index):
        val = index.data()
        i = editor.findText(val)
        editor.setCurrentIndex(i if i >= 0 else 0)

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText())


# ==================================================
# OPC TYPE
# ==================================================
class OPCTypeDelegate(BaseComboDelegate):
    """
    OPC Communication Type
    """
    VALUES = [
        "UA",   # OPC Unified Architecture
        "DA"    # OPC Classic Data Access
    ]


# ==================================================
# MODBUS REGISTER TYPE
# ==================================================
class ModbusTypeDelegate(BaseComboDelegate):
    """
    Modbus Object Type
    """
    VALUES = [
        "coil",              # 0xxxx
        "discrete_input",    # 1xxxx
        "holding_register",  # 4xxxx
        "input_register"     # 3xxxx
    ]


# ==================================================
# DATA TYPE (Industrial Standard)
# ==================================================
class DataTypeDelegate(BaseComboDelegate):
    """
    IEC / OPC / Modbus Data Types
    """
    VALUES = [
        "BOOL",      # 1 bit (coil)
        "INT16",
        "UINT16",
        "INT32",
        "UINT32",
        "FLOAT32",
        "FLOAT64"
    ]


# ==================================================
# BYTE / WORD SWAP (Endianness Handling)
# ==================================================
class SwapDelegate(BaseComboDelegate):
    """
    Modbus Register Endianness
    """
    VALUES = [
        "NONE",             # Big Endian (AB CD)
        "WORD_SWAP",        # CD AB
        "BYTE_SWAP",        # BA DC
        "WORD_BYTE_SWAP"    # DC BA
    ]
