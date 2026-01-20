import sys

if sys.platform != "win32":
    # 🔹 MOCK for macOS / Linux
    class OPCDAClient:
        def __init__(self, server):
            self.server = server

        def connect(self):
            print("[OPC DA MOCK] connect")

        def read(self, tag):
            return 123  # mock value

        def disconnect(self):
            print("[OPC DA MOCK] disconnect")

else:
    # 🔹 REAL OPC DA (Windows only)
    import OpenOPC

    class OPCDAClient:
        def __init__(self, server):
            self.opc = OpenOPC.client()
            self.server = server

        def connect(self):
            self.opc.connect(self.server)

        def read(self, tag):
            return self.opc.read(tag)[0]

        def disconnect(self):
            self.opc.close()
