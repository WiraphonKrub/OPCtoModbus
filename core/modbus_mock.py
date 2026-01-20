class ModbusMock:
    def write_tags(self, values):
        for tag, val in values.items():
            print(f"[MODBUS] Write {tag} = {val}")
