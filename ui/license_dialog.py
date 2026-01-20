from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QTextEdit, QPushButton, QMessageBox
)

from licensing import (
    set_license_key,
    verify_license_signed,
    check_startup_license
)


class LicenseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Enter License")
        self.resize(520, 320)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Paste your license key below:"))

        self.text = QTextEdit()
        self.text.setPlaceholderText("LICENSE_KEY_HERE")
        layout.addWidget(self.text)

        self.btn_verify = QPushButton("Verify & Save")
        self.btn_verify.clicked.connect(self.verify_and_save)
        layout.addWidget(self.btn_verify)

    def verify_and_save(self):
        key = self.text.toPlainText().strip()
        if not key:
            QMessageBox.warning(self, "License", "License key is empty")
            return

        # ✅ verify_license_signed now returns 3 values: (ok, msg, payload)
        ok, msg, payload = verify_license_signed(key)

        if not ok:
            QMessageBox.critical(self, "License Invalid", msg)
            return

        set_license_key(key)

        st = check_startup_license()
        QMessageBox.information(self, "License Activated", st.message)
        self.accept()
