from pymodbus.client import AsyncModbusTcpClient
from pymodbus.payload import BinaryPayloadBuilder
from pymodbus.constants import Endian

class ModbusClient:
    def __init__(self, host, port):
        self.client = AsyncModbusTcpClient(host, port)

    async def connect(self):
        await self.client.connect()

    async def write_value(self, tag, value):
        addr = tag["modbus"]["address"]
        dtype = tag["data_type"]

        if dtype == "INT16":
            await self.client.write_register(addr, int(value))
        elif dtype == "FLOAT32":
            builder = BinaryPayloadBuilder(
                byteorder=Endian.Big, wordorder=Endian.Big
            )
            builder.add_32bit_float(float(value))
            await self.client.write_registers(addr, builder.to_registers())
        elif dtype == "BOOL":
            await self.client.write_coil(addr, bool(value))
