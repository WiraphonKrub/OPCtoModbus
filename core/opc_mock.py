import random

class OPCMock:
    def read_tags(self, tags):
        data = {}
        for t in tags:
            if t["type"] == "INT16":
                data[t["name"]] = random.randint(0, 100)
            elif t["type"] == "FLOAT32":
                data[t["name"]] = round(random.uniform(0, 10), 2)
            elif t["type"] == "BOOL":
                data[t["name"]] = random.choice([True, False])
        return data
      
