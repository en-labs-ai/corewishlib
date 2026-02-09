"""
AES Encryption / Decryption utility.
Provides symmetric encryption using AES-CBC with PKCS7 padding.

Usage:
    from corewishlib.crypto import AESCipher
    cipher = AESCipher(key="my-secret-key-32-chars-long!!!!!")
    encrypted = cipher.encrypt("hello world")
    decrypted = cipher.decrypt(encrypted)
"""

import base64
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes


class AESCipher:
    """AES-CBC encryption with PKCS7 padding."""

    BLOCK_SIZE = 16

    def __init__(self, key: str):
        self.key = hashlib.sha256(key.encode("utf-8")).digest()

    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext and return base64-encoded ciphertext (IV prepended)."""
        iv = get_random_bytes(self.BLOCK_SIZE)
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        padded = pad(plaintext.encode("utf-8"), self.BLOCK_SIZE)
        encrypted = cipher.encrypt(padded)
        return base64.b64encode(iv + encrypted).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        """Decrypt base64-encoded ciphertext (IV prepended) and return plaintext."""
        raw = base64.b64decode(ciphertext)
        iv = raw[: self.BLOCK_SIZE]
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        decrypted = unpad(cipher.decrypt(raw[self.BLOCK_SIZE:]), self.BLOCK_SIZE)
        return decrypted.decode("utf-8")
