import time

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QMessageBox, QLabel, QMenuBar
)
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt

from licensing import check_startup_license
from ui.license_dialog import LicenseDialog
from ui.config_window import ConfigWindow
from ui.tag_mapping_window import TagMappingWindow
from runner import GatewayRunner



class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("OPC ↔ Modbus Gateway")
        self.resize(900, 650)

        # ---------------- STATE ----------------
        self._running = False
        self._license_status = None

        # ---------------- RUNNER ----------------
        self.runner = GatewayRunner(self.add_log)

        # ---------------- MENU ----------------
        menubar = QMenuBar(self)
        help_menu = menubar.addMenu("Help")

        act_license_info = QAction("License Info", self)
        act_license_info.triggered.connect(self.show_license_info)
        help_menu.addAction(act_license_info)

        self.setMenuBar(menubar)

        # ---------------- UI ----------------
        central = QWidget(self)
        layout = QVBoxLayout(central)

        # --- Top bar ---
        top = QHBoxLayout()

        self.lbl_trial = QLabel("")
        self.lbl_trial.setAlignment(Qt.AlignLeft)
        self.lbl_trial.setStyleSheet("font-weight: bold")

        self.btn_enter_license = QPushButton("Enter License")
        self.btn_enter_license.clicked.connect(self.enter_license)

        top.addWidget(self.lbl_trial)
        top.addStretch()
        top.addWidget(self.btn_enter_license)

        layout.addLayout(top)

        # --- Buttons ---
        self.btn_start = QPushButton("Start")
        self.btn_stop = QPushButton("Stop")
        self.btn_config = QPushButton("Config")
        self.btn_mapping = QPushButton("Tag Mapping")

        self.btn_stop.setEnabled(False)

        layout.addWidget(self.btn_start)
        layout.addWidget(self.btn_stop)
        layout.addWidget(self.btn_config)
        layout.addWidget(self.btn_mapping)

        # --- Log ---
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setAlignment(Qt.AlignTop)
        layout.addWidget(self.log)

        self.setCentralWidget(central)

        # ---------------- SIGNALS ----------------
        self.btn_start.clicked.connect(self.start_gateway)
        self.btn_stop.clicked.connect(self.stop_gateway)
        self.btn_config.clicked.connect(self.open_config)
        self.btn_mapping.clicked.connect(self.open_mapping)

        # ---------------- INIT ----------------
        self.add_log("Application started")
        self.refresh_license_state()

    # ==================================================
    # LICENSE
    # ==================================================
    def refresh_license_state(self):
        st = check_startup_license()
        self._license_status = st

        self.add_log(st.message)

        if st.mode == "trial":
            self.lbl_trial.setText(f"🧪 Trial: {st.days_left} day(s) left")
            self.lbl_trial.setStyleSheet("color: orange; font-weight: bold")
            self.btn_start.setEnabled(True)

        elif st.mode == "perpetual":
            self.lbl_trial.setText("✅ Licensed (Perpetual)")
            self.lbl_trial.setStyleSheet("color: green; font-weight: bold")
            self.btn_start.setEnabled(True)

        else:  # expired
            self.lbl_trial.setText("❌ Trial Expired")
            self.lbl_trial.setStyleSheet("color: red; font-weight: bold")
            self.btn_start.setEnabled(False)

            QMessageBox.warning(
                self,
                "License Required",
                st.message + "\n\nPlease enter a license key."
            )

    def enter_license(self):
        dlg = LicenseDialog(self)
        if dlg.exec():
            # re-check license immediately (no restart)
            self.refresh_license_state()

    def show_license_info(self):
        st = self._license_status or check_startup_license()
        QMessageBox.information(
            self,
            "License Info",
            f"Mode: {st.mode}\n"
            f"Days left: {st.days_left}\n\n"
            f"{st.message}"
        )

    # ==================================================
    # UI ACTIONS
    # ==================================================
    def open_config(self):
        try:
            dlg = ConfigWindow(self)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Config Error", str(e))

    def open_mapping(self):
        try:
            dlg = TagMappingWindow(self, log_callback=self.add_log)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Mapping Error", str(e))

    def start_gateway(self):
        if self._running:
            self.add_log("⚠ Gateway already running")
            return

        if self._license_status and not self._license_status.ok:
            QMessageBox.warning(self, "License", "License required to start gateway")
            return

        self.add_log("▶ Starting gateway ...")
        ok = self.runner.start()
        if ok is False:
            self.add_log("🚫 Start aborted")
            return

        self._running = True
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)

    def stop_gateway(self):
        if not self._running:
            return

        self.add_log("■ Stopping gateway ...")
        self.runner.stop()

        self._running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.add_log("Gateway stopped")

    # ==================================================
    # LOGGING
    # ==================================================
    def add_log(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {msg}")

    # ==================================================
    # WINDOW CLOSE
    # ==================================================
    def closeEvent(self, event):
        if self._running:
            self.stop_gateway()
        event.accept()
