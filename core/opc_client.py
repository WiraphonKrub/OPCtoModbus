class BaseOPCClient:
    def connect(self):
        raise NotImplementedError

    def read(self, node_id):
        raise NotImplementedError

    def disconnect(self):
        raise NotImplementedError
