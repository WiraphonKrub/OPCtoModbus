import asyncio

# Try to use asyncua if available; otherwise provide informative errors
try:
    from asyncua import Client as AsyncUAClient
except Exception:
    AsyncUAClient = None


class OPCUAClientWrapper:
    """Minimal wrapper around asyncua.Client (async) with connect/disconnect."""

    def __init__(self, endpoint: str, log_callback=None, timeout=5):
        self.endpoint = endpoint
        self._client = None
        self._log = log_callback or (lambda m: None)
        self._timeout = timeout

    async def connect(self):
        if AsyncUAClient is None:
            raise RuntimeError("asyncua not installed; install 'asyncua' to use OPC UA client")
        self._client = AsyncUAClient(self.endpoint)
        try:
            await asyncio.wait_for(self._client.connect(), timeout=self._timeout)
        except Exception as e:
            # bubble OSError or other exceptions for caller to handle/retry
            self._log(f"OPCUA connect exception: {e}")
            raise

    async def disconnect(self):
        if self._client:
            try:
                await asyncio.wait_for(self._client.disconnect(), timeout=self._timeout)
            except Exception as e:
                self._log(f"OPCUA disconnect exception: {e}")
            finally:
                self._client = None

    # optional helpers (not used by gateway mock)
    async def read_tag(self, tagid):
        if not self._client:
            raise RuntimeError("not connected")
        # implement tag read via self._client if needed
        raise NotImplementedError
