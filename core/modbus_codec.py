import struct


def expected_length(datatype):
    return {
        "BOOL": 1,
        "INT16": 1,
        "UINT16": 1,
        "INT32": 2,
        "UINT32": 2,
        "FLOAT32": 2,
        "FLOAT64": 4,
    }.get(datatype, 1)


def apply_swap(registers, swap):
    if swap == "WORD_SWAP":
        return list(reversed(registers))

    if swap == "BYTE_SWAP":
        return [
            ((r & 0xFF) << 8) | ((r >> 8) & 0xFF)
            for r in registers
        ]

    if swap == "WORD_BYTE_SWAP":
        regs = list(reversed(registers))
        return [
            ((r & 0xFF) << 8) | ((r >> 8) & 0xFF)
            for r in regs
        ]

    return registers


def encode_value(value, datatype, swap="NONE"):
    if datatype == "BOOL":
        return [1 if value else 0]

    fmt_map = {
        "INT16": ">h",
        "UINT16": ">H",
        "INT32": ">i",
        "UINT32": ">I",
        "FLOAT32": ">f",
        "FLOAT64": ">d",
    }

    fmt = fmt_map.get(datatype)
    if not fmt:
        raise ValueError(f"Unsupported datatype {datatype}")

    raw = struct.pack(fmt, value)

    regs = [
        (raw[i] << 8) | raw[i + 1]
        for i in range(0, len(raw), 2)
    ]

    return apply_swap(regs, swap)


def decode_registers(registers, datatype, swap="NONE"):
    registers = apply_swap(registers, swap)

    if datatype == "BOOL":
        return bool(registers[0])

    raw = bytearray()
    for r in registers:
        raw.append((r >> 8) & 0xFF)
        raw.append(r & 0xFF)

    fmt_map = {
        "INT16": ">h",
        "UINT16": ">H",
        "INT32": ">i",
        "UINT32": ">I",
        "FLOAT32": ">f",
        "FLOAT64": ">d",
    }

    fmt = fmt_map.get(datatype)
    if not fmt:
        raise ValueError(f"Unsupported datatype {datatype}")

    return struct.unpack(fmt, raw)[0]
