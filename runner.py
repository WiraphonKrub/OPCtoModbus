# runner.py
import threading
import asyncio
from pathlib import Path
import yaml
from gateway import OPCModbusGateway
from opc_ua_client import OPCUAClientWrapper

CONFIG_PATH = Path(__file__).parent / "config.yaml"


class GatewayRunner:
    def __init__(self, log_callback=print):
        self.log = log_callback
        self.thread = None       # thread for event loop
        self.loop = None
        self.gateway = OPCModbusGateway(log_callback)
        self._task = None

    def load_config(self):
        if CONFIG_PATH.exists():
            return yaml.safe_load(CONFIG_PATH.read_text()) or {}
        return {}

    def apply_config(self):
        cfg = self.load_config()
        self.gateway.apply_config(cfg)
        # create OPC client if connection is OPC UA
        if cfg.get("connection") == "OPC UA":
            # build endpoint from source_ip and maybe port/path
            src = cfg.get("source_ip")
            # assume default opc ua endpoint if not provided; user can store full endpoint in config later
            endpoint = cfg.get("opc_endpoint") or f"opc.tcp://{src}:4840"
            self.gateway.opc = OPCUAClientWrapper(endpoint, log_callback=self.log)
        else:
            self.gateway.opc = None

    # -----------------------------------------
    def start(self):
        # start worker thread first (polling)
        self.apply_config()
        self.gateway.start()

        if self.thread and self.thread.is_alive():
            self.log("Event loop already running")
            return

        self.log("Starting gateway event loop thread...")

        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    # -----------------------------------------
    def _run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        async def _start_wrapper():
            try:
                if self.gateway.opc:
                    await self.gateway.connect_async()
                else:
                    self.log("No OPC client configured; skipping async connect")
            except Exception as e:
                self.log(f"Gateway async start error: {e}")
                raise

        self._task = self.loop.create_task(_start_wrapper())

        try:
            self.loop.run_forever()
        except Exception as e:
            self.log(f"Event loop error: {e}")
        finally:
            try:
                tasks = [t for t in asyncio.all_tasks(self.loop) if not t.done()]
                for t in tasks:
                    t.cancel()
                if tasks:
                    self.loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))
                self.loop.run_until_complete(self.loop.shutdown_asyncgens())
            except Exception as e:
                self.log(f"Error during loop shutdown: {e}")
            try:
                self.loop.close()
            except Exception as e:
                self.log(f"Error closing loop: {e}")
            finally:
                self.loop = None
                self.thread = None
                self.log("Event loop closed")

    # -----------------------------------------
    def stop(self, timeout=5):
        # stop worker thread
        self.gateway.stop(timeout=timeout)

        if not self.loop:
            return

        self.log("Stopping gateway event loop...")

        async def _stop_and_shutdown():
            try:
                await self.gateway.disconnect_async()
            except Exception as e:
                self.log(f"Error during gateway disconnect: {e}")

            # cancel remaining tasks (except current)
            current = asyncio.current_task()
            tasks = [t for t in asyncio.all_tasks() if t is not current]
            for t in tasks:
                t.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

            self.loop.stop()

        fut = asyncio.run_coroutine_threadsafe(_stop_and_shutdown(), self.loop)
        try:
            fut.result(timeout=timeout)
        except Exception as e:
            self.log(f"Error waiting for shutdown: {e}")

        if self.thread:
            self.thread.join(timeout)

        self.log("Gateway stopped")

