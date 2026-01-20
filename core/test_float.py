from pymodbus.client import ModbusTcpClient
from modbus_codec import encode_value, decode_value
import struct

client = ModbusTcpClient("127.0.0.1", port=5020)
client.connect()

value = 12.34
raw = encode_value(value, "FLOAT32", "WORD")
regs = struct.unpack(">HH", raw)

client.write_registers(0, regs)

rr = client.read_holding_registers(0, 2)
raw_back = struct.pack(">HH", *rr.registers)
decoded = decode_value(raw_back, "FLOAT32", "WORD")

print("Original:", value)
print("Decoded :", decoded)

client.close()
