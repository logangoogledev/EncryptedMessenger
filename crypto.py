from nacl.public import PrivateKey, Box
from nacl.signing import SigningKey
from nacl.utils import random

class Identity:
    def __init__(self):
        self.signing_key = SigningKey.generate()
        self.verify_key = self.signing_key.verify_key
        self.private_key = PrivateKey.generate()
        self.public_key = self.private_key.public_key

class Session:
    def __init__(self, my_private, peer_public):
        self.box = Box(my_private, peer_public)

    def encrypt(self, data: bytes) -> bytes:
        return self.box.encrypt(data, random(Box.NONCE_SIZE))

    def decrypt(self, data: bytes) -> bytes:
        return self.box.decrypt(data)
