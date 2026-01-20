import threading
import time
import asyncio
from mapping_loader import load_mapping

class OPCModbusGateway:
    def __init__(self, log_callback):
        self.log = log_callback
        self.running = False
        self.connected = False
        self.mapping = load_mapping()
        self._thread = None
        # will be set via apply_config()
        self.opc = None
        self.slave = None
        self.port = None
        self.source_ip = None
        self.dest_ip = None
        self.connection = None
        self._last_wait_log = 0

    def apply_config(self, cfg: dict):
        """Apply config dict from config.yaml (called by runner)."""
        self.slave = cfg.get("slave")
        self.port = cfg.get("port")
        self.source_ip = cfg.get("source_ip")
        self.dest_ip = cfg.get("dest_ip")
        self.connection = cfg.get("connection")
        # opc client should be created by runner and assigned to self.opc,
        # runner may call gateway.apply_config then set gateway.opc = OPCUAClientWrapper(...)
        self.log(f"Config applied: slave={self.slave} port={self.port} conn={self.connection}")

    async def connect_async(self, retry=5, base_delay=1):
        """Attempt async OPC connect with retries. Sets self.connected True on success."""
        attempt = 0
        delay = base_delay
        while attempt < retry and not self.connected:
            try:
                self.log(f"Attempting OPC connect (attempt {attempt+1}/{retry})")
                if not self.opc:
                    raise RuntimeError("OPC client not initialized")
                await self.opc.connect()
                self.log("OPC connected")
                self.connected = True
                return True
            except OSError as e:
                self.log(f"OPC connect OSError: {e} (attempt {attempt+1}/{retry})")
            except Exception as e:
                self.log(f"Unexpected error during OPC connect: {e}")
            attempt += 1
            if attempt < retry:
                await asyncio.sleep(delay)
                delay = min(delay * 2, 10)

        self.log("OPC connect failed after retries")
        return False

    async def disconnect_async(self):
        """Async disconnect (if opc client present)."""
        try:
            if self.opc:
                await self.opc.disconnect()
        except Exception as e:
            self.log(f"Error disconnecting OPC client: {e}")
        finally:
            self.connected = False

    def start(self):
        """Start gateway worker thread (non-blocking)."""
        if self.running:
            self.log("Gateway already running")
            return

        self._thread = threading.Thread(target=self.run, daemon=True)
        self._thread.start()

    def run(self):
        """Main worker loop — will WAIT until connected before processing tags."""
        self.running = True
        self.log("🟢 Gateway worker started")

        while self.running:
            if not self.connected:
                # reduce spam: log once every 5 seconds
                now = time.time()
                if now - self._last_wait_log > 5:
                    self.log("Gateway not connected yet — waiting to process tags")
                    self._last_wait_log = now
                time.sleep(1)
                continue

            for tag in self.mapping:
                try:
                    self.process_tag(tag)
                except Exception as e:
                    self.log(f"Error processing tag {tag.get('tag')}: {e}")

            time.sleep(1)

        self.log("🔴 Gateway worker stopped")

    def stop(self, timeout=5):
        """Stop the gateway worker thread and set connected False."""
        self.running = False
        self.connected = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                self.log("Warning: gateway thread did not exit within timeout")

    # ---------------------------------------
    def process_tag(self, tag):
        tag_name = tag["tag"]
        slave = tag.get("slave_id", self.slave)
        mb = tag["modbus"]

        # OPC read: if connected and opc client implements read, try it; otherwise use mock
        value = None
        try:
            if self.connected and hasattr(self.opc, "read_tag") and asyncio.iscoroutinefunction(self.opc.read_tag):
                # sync call not possible here; keep mock for now — runner/OPC client can push values instead
                value = self.mock_opc_read(tag_name)
            else:
                value = self.mock_opc_read(tag_name)
        except Exception as e:
            self.log(f"Error reading OPC for {tag_name}: {e}")
            value = None

        self.log(f"📥 READ OPC | Tag={tag_name} | Value={value}")

        # MOCK MODBUS WRITE (replace with real modbus client integration)
        try:
            self.mock_modbus_write(slave, mb, value)
            self.log(
                f"📤 WRITE MB | Slave={slave} | {mb['type']}@{mb['address']} | {mb['datatype']}={value}"
            )
        except Exception as e:
            self.log(f"Error writing Modbus for {tag_name}: {e}")

    # ---------------------------------------
    def mock_opc_read(self, tag):
        return 12.34

    def mock_modbus_write(self, slave, mb, value):
        # placeholder: integrate pymodbus here if needed
        pass
