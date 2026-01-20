import os
import sys
import socket
import shutil
import threading
from pathlib import Path

import yaml

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QHBoxLayout,
    QMessageBox
)

# Optional deps
try:
    from asyncua import Client as OPCUAClient
except Exception:
    OPCUAClient = None

try:
    from pymodbus.client import ModbusTcpClient
except Exception:
    ModbusTcpClient = None


APP_NAME = "OPCModbusGateway"
CONFIG_FILENAME = "config.yaml"


# ==================================================
# Paths (source + PyInstaller .app safe)
# ==================================================
def _resource_path(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def _app_data_dir() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path.home() / f".{APP_NAME}"


def _ensure_writable_file(filename: str) -> Path:
    dst_dir = _app_data_dir()
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / filename
    if dst.exists():
        return dst

    src = _resource_path(filename)
    if src.exists():
        shutil.copy2(src, dst)
        return dst

    src2 = Path(os.path.abspath(".")) / filename
    if src2.exists():
        shutil.copy2(src2, dst)
        return dst

    dst.write_text("", encoding="utf-8")
    return dst


CONFIG_PATH = _ensure_writable_file(CONFIG_FILENAME)


# ==================================================
# YAML helpers
# ==================================================
def _safe_load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    txt = path.read_text(encoding="utf-8").strip()
    if not txt:
        return {}
    return yaml.safe_load(txt) or {}


def _safe_dump_yaml(path: Path, data: dict):
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


# ==================================================
# Normalize PLC list
# ==================================================
def _normalize_plcs(cfg: dict) -> list:
    modbus = cfg.get("modbus") or {}
    plcs = modbus.get("plcs")
    if isinstance(plcs, list):
        out = []
        for i, p in enumerate(plcs):
            if not isinstance(p, dict):
                continue
            out.append({
                "name": p.get("name", f"PLC{i+1}"),
                "host": (p.get("host") or p.get("ip") or "").strip(),
                "port": int(p.get("port", 502) or 502),
            })
        return out

    if isinstance(cfg.get("modbus_plcs"), list):
        out = []
        for i, p in enumerate(cfg["modbus_plcs"]):
            if not isinstance(p, dict):
                continue
            out.append({
                "name": p.get("name", f"PLC{i+1}"),
                "host": (p.get("host") or p.get("ip") or "").strip(),
                "port": int(p.get("port", 502) or 502),
            })
        return out

    if isinstance(cfg.get("plcs"), dict):
        out = []
        for name, p in cfg["plcs"].items():
            if not isinstance(p, dict):
                continue
            out.append({
                "name": str(name),
                "host": (p.get("host") or p.get("ip") or "").strip(),
                "port": int(p.get("port", 502) or 502),
            })
        return out

    if isinstance(cfg.get("plcs"), list):
        out = []
        for i, p in enumerate(cfg["plcs"]):
            if not isinstance(p, dict):
                continue
            out.append({
                "name": p.get("name", f"PLC{i+1}"),
                "host": (p.get("host") or p.get("ip") or "").strip(),
                "port": int(p.get("port", 502) or 502),
            })
        return out

    return []


# ==================================================
# Connection test helpers
# ==================================================
def _tcp_ping(host: str, port: int, timeout: float = 3.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, f"TCP OK {host}:{port}"
    except Exception as e:
        return False, f"TCP FAIL {host}:{port} ({e})"


def _test_modbus_tcp(host: str, port: int, timeout: float = 3.0) -> tuple[bool, str]:
    if ModbusTcpClient is None:
        return False, "pymodbus not installed (pip install pymodbus)"

    try:
        cli = ModbusTcpClient(host=host, port=port, timeout=timeout)
        ok = bool(cli.connect())
        cli.close()
        return ok, f"Modbus TCP {'OK' if ok else 'FAIL'} {host}:{port}"
    except Exception as e:
        return False, f"Modbus TCP FAIL {host}:{port} ({e})"


def _test_opc_ua(endpoint: str, timeout: float = 5.0) -> tuple[bool, str]:
    if OPCUAClient is None:
        return False, "asyncua not installed (pip install asyncua)"

    try:
        import asyncio

        async def _run():
            client = OPCUAClient(url=endpoint, timeout=timeout)
            await client.connect()
            await client.disconnect()

        asyncio.run(_run())
        return True, f"OPC UA OK {endpoint}"
    except Exception as e:
        return False, f"OPC UA FAIL {endpoint} ({e})"


def _build_opc_endpoint(ip: str, port: int) -> str:
    return f"opc.tcp://{ip}:{port}"


# ==================================================
# UI
# ==================================================
class ConfigWindow(QDialog):
    test_done = Signal(bool, str)

    def __init__(self, parent=None, log_callback=None):
        super().__init__(parent)
        self.setWindowTitle("Gateway Config")
        self.resize(560, 280)

        self._log_cb = log_callback

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # ✅ OPC fields: IP + PORT only
        self.opc_ip = QLineEdit()
        self.opc_port = QLineEdit()
        self.opc_type = QLineEdit()

        form.addRow("OPC IP:", self.opc_ip)
        form.addRow("OPC Port:", self.opc_port)
        form.addRow("OPC Type (UA/DA):", self.opc_type)

        layout.addLayout(form)

        # Buttons
        btn_layout = QHBoxLayout()
        self.btn_test = QPushButton("Test Connection")
        btn_save = QPushButton("Save")
        btn_cancel = QPushButton("Cancel")

        self.btn_test.clicked.connect(self.test_connection)
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(self.btn_test)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

        self.test_done.connect(self.on_test_done)

        self.load()

    def log(self, msg: str):
        if callable(self._log_cb):
            self._log_cb(msg)

    # ----------------------------
    # Load / Save
    # ----------------------------
    def load(self):
        cfg = _safe_load_yaml(CONFIG_PATH)
        opc = cfg.get("opc", {}) or {}

        # backward compatible: if endpoint exists, try parse ip/port
        ip = (opc.get("ip") or "").strip()
        port = opc.get("port")

        if not ip and isinstance(opc.get("endpoint"), str):
            ep = opc["endpoint"].strip()
            # very simple parse: opc.tcp://ip:port
            if ep.startswith("opc.tcp://"):
                try:
                    rest = ep.replace("opc.tcp://", "")
                    host, p = rest.split(":")
                    ip = host.strip()
                    port = int(p.strip())
                except Exception:
                    pass

        self.opc_ip.setText(ip or "127.0.0.1")
        self.opc_port.setText(str(port or 4840))
        self.opc_type.setText((opc.get("type", "UA") or "UA").upper())

    def _read_opc_ip_port(self) -> tuple[str, int]:
        ip = self.opc_ip.text().strip()
        port_txt = self.opc_port.text().strip()

        if not ip:
            raise ValueError("OPC IP is empty")

        try:
            port = int(port_txt)
        except Exception:
            raise ValueError("OPC Port must be an integer")

        if not (1 <= port <= 65535):
            raise ValueError("OPC Port must be 1–65535")

        return ip, port

    def collect_cfg_from_ui(self) -> dict:
        cfg = _safe_load_yaml(CONFIG_PATH)

        ip, port = self._read_opc_ip_port()
        opc_type = (self.opc_type.text().strip() or "UA").upper()
        endpoint = _build_opc_endpoint(ip, port)

        # store both (easy for UI + compatible for code)
        cfg["opc"] = {
            "type": opc_type,
            "ip": ip,
            "port": port,
            "endpoint": endpoint,
        }

        plcs = _normalize_plcs(cfg)
        cfg["modbus"] = cfg.get("modbus") or {}
        cfg["modbus"]["plcs"] = plcs

        return cfg

    def save(self):
        try:
            cfg = self.collect_cfg_from_ui()
            _safe_dump_yaml(CONFIG_PATH, cfg)
            self.log(f"Config saved -> {CONFIG_PATH}")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Save Error", str(e))

    # ----------------------------
    # Test Connection
    # ----------------------------
    def test_connection(self):
        try:
            cfg = self.collect_cfg_from_ui()
        except Exception as e:
            QMessageBox.critical(self, "Test Error", str(e))
            return

        self.btn_test.setEnabled(False)
        self.btn_test.setText("Testing...")

        def worker():
            ok_all, text = self._run_connection_test(cfg)
            self.test_done.emit(ok_all, text)

        threading.Thread(target=worker, daemon=True).start()

    def _run_connection_test(self, cfg: dict) -> tuple[bool, str]:
        lines = []
        ok_all = True

        opc = cfg.get("opc", {}) or {}
        opc_type = (opc.get("type") or "UA").upper()
        endpoint = (opc.get("endpoint") or "").strip()

        # OPC test
        if opc_type == "UA":
            ok, msg = _test_opc_ua(endpoint)
            ok_all = ok_all and ok
            lines.append(msg)
        elif opc_type == "DA":
            ok_all = False
            lines.append("OPC DA test: Windows only (DCOM). On macOS skip.")
        else:
            ok_all = False
            lines.append(f"Unknown OPC type: {opc_type}")

        # PLC tests (Modbus TCP)
        plcs = (cfg.get("modbus") or {}).get("plcs") or []
        if not plcs:
            ok_all = False
            lines.append("No PLCs configured (modbus.plcs is empty)")
        else:
            for plc in plcs:
                name = plc.get("name", "PLC")
                host = (plc.get("host") or "").strip()
                port = int(plc.get("port", 502) or 502)

                if not host:
                    ok_all = False
                    lines.append(f"[{name}] host is empty")
                    continue

                ok, msg = _tcp_ping(host, port)
                ok_all = ok_all and ok
                lines.append(f"[{name}] {msg}")

                ok2, msg2 = _test_modbus_tcp(host, port)
                ok_all = ok_all and ok2
                lines.append(f"[{name}] {msg2}")

        return ok_all, "\n".join(lines)

    def on_test_done(self, ok_all: bool, text: str):
        self.btn_test.setEnabled(True)
        self.btn_test.setText("Test Connection")

        self.log("Test Connection finished")
        self.log(text.replace("\n", " | "))

        if ok_all:
            QMessageBox.information(self, "Test Connection", "✅ OK\n\n" + text)
        else:
            QMessageBox.warning(self, "Test Connection", "❌ FAILED\n\n" + text)
