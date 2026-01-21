from nacl.public import PrivateKey

class PreKeyBundle:
    def __init__(self, count=5):
        self.keys = [PrivateKey.generate() for _ in range(count)]

    def publish(self):
        return [k.public_key.encode().hex() for k in self.keys]

    def consume(self):
        return self.keys.pop(0) if self.keys else None
