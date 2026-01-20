def convert_value(value, dtype):
    if dtype == "INT16":
        return int(value)
    if dtype == "INT32":
        return int(value)
    if dtype == "FLOAT32":
        return float(value)
    if dtype == "BOOL":
        return bool(value)
    return value
