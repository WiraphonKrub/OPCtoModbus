from opc_ua_client import OPCUAClient
from opc_da_client import OPCDAClient

def create_opc_client(cfg):
    if cfg["type"] == "UA":
        return OPCUAClient(cfg["endpoint"])
    elif cfg["type"] == "DA":
        return OPCDAClient(cfg["da_server"])
    else:
        raise ValueError("Unknown OPC type")
