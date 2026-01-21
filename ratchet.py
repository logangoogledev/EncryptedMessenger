from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from nacl.secret import SecretBox
from nacl.utils import random

class DoubleRatchet:
    def __init__(self, root_key: bytes):
        self.chain_key = root_key

    def _derive(self, key, info):
        return HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=info,
        ).derive(key)

    def next_key(self):
        self.chain_key = self._derive(self.chain_key, b"chain")
        return self._derive(self.chain_key, b"msg")

    def encrypt(self, plaintext: bytes) -> bytes:
        key = self.next_key()
        box = SecretBox(key)
        return box.encrypt(plaintext, random(SecretBox.NONCE_SIZE))

    def decrypt(self, ciphertext: bytes) -> bytes:
        key = self.next_key()
        box = SecretBox(key)
        return box.decrypt(ciphertext)
