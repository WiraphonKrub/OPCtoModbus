import asyncio
import socket
from dataclasses import dataclass
from typing import Dict, Any, Tuple

from PySide6.QtCore import QObject, Signal, QThread

# OPC UA
try:
    from asyncua import Client as OPCUAClient
except Exception:
    OPCUAClient = None

# Modbus TCP
try:
    from pymodbus.client import AsyncModbusTcpClient
except Exception:
    AsyncModbusTcpClient = None


@dataclass
class TestResult:
    ok: bool
    message: str


def _tcp_ping(host: str, port: int, timeout: float = 3.0) -> TestResult:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return TestResult(True, f"TCP connect OK: {host}:{port}")
    except Exception as e:
        return TestResult(False, f"TCP connect FAILED: {host}:{port} ({e})")


async def _test_opc_ua(endpoint: str, timeout: float = 5.0) -> TestResult:
    if OPCUAClient is None:
        return TestResult(False, "asyncua not installed (pip install asyncua)")

    try:
        client = OPCUAClient(url=endpoint, timeout=timeout)
        await client.connect()
        await client.disconnect()
        return TestResult(True, f"OPC UA connect OK: {endpoint}")
    except Exception as e:
        return TestResult(False, f"OPC UA connect FAILED: {endpoint} ({e})")


async def _test_modbus_tcp(host: str, port: int, timeout: float = 3.0) -> TestResult:
    if AsyncModbusTcpClient is None:
        return TestResult(False, "pymodbus not installed (pip install pymodbus)")

    try:
        client = AsyncModbusTcpClient(host=host, port=port, timeout=timeout)
        await client.connect()
        ok = bool(client.connected)
        await client.close()
        if ok:
            return TestResult(True, f"Modbus TCP connect OK: {host}:{port}")
        return TestResult(False, f"Modbus TCP connect FAILED: {host}:{port}")
    except Exception as e:
        return TestResult(False, f"Modbus TCP connect FAILED: {host}:{port} ({e})")


class ConnectionTestWorker(QObject):
    finished = Signal(bool, str)

    def __init__(self, cfg: Dict[str, Any]):
        super().__init__()
        self.cfg = cfg

    def run(self):
        """
        Runs in a QThread.
        """
        try:
            msg_lines = []
            ok_all = True

            # --- OPC ---
            opc = self.cfg.get("opc", {})
            opc_type = (opc.get("type") or "UA").upper()

            if opc_type == "UA":
                endpoint = opc.get("endpoint", "")
                if not endpoint:
                    return self.finished.emit(False, "OPC UA endpoint is empty")

                res = asyncio.run(_test_opc_ua(endpoint))
                msg_lines.append(res.message)
                ok_all = ok_all and res.ok

            elif opc_type == "DA":
                # DA test only on Windows; here just do a hint
                msg_lines.append("OPC DA test: requires Windows + DCOM (skip on macOS)")
                ok_all = False

            # --- Modbus (test all PLCs) ---
            modbus = self.cfg.get("modbus", {})
            plcs = modbus.get("plcs", [])  # normalized list: [{name,host,port}, ...]

            if not plcs:
                msg_lines.append("No PLCs configured in modbus.plcs")
                ok_all = False
            else:
                for plc in plcs:
                    host = plc.get("host", "")
                    port = int(plc.get("port", 502))
                    # 1) basic TCP test
                    tcp = _tcp_ping(host, port, timeout=3.0)
                    msg_lines.append(f"[{plc.get('name','PLC')}] {tcp.message}")
                    ok_all = ok_all and tcp.ok

                    # 2) Modbus handshake (optional but better)
                    res = asyncio.run(_test_modbus_tcp(host, port, timeout=3.0))
                    msg_lines.append(f"[{plc.get('name','PLC')}] {res.message}")
                    ok_all = ok_all and res.ok

            self.finished.emit(ok_all, "\n".join(msg_lines))

        except Exception as e:
            self.finished.emit(False, f"Test crashed: {e}")
