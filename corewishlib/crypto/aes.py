"""
AES symmetric encryption utilities.

Two ciphers are provided:

- ``AESGCMCipher`` — AES-256-GCM, *authenticated* encryption. Tampered or
  truncated ciphertext is rejected on decrypt. Use this for new code.
- ``AESCipher`` — AES-256-CBC with PKCS7 padding. Kept for compatibility with
  data already encrypted by earlier versions; CBC provides confidentiality
  only, not integrity.

Usage:
    from corewishlib.crypto import AESGCMCipher

    cipher = AESGCMCipher(key="my-secret-key")
    token = cipher.encrypt("hello world")
    assert cipher.decrypt(token) == "hello world"

    # Optionally bind the ciphertext to its context (not secret, but must match):
    token = cipher.encrypt("4111-1111", associated_data="user:42")
    cipher.decrypt(token, associated_data="user:42")
"""

import base64
import hashlib
from typing import Optional

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad


def _derive_key(key: str) -> bytes:
    """Stretch an arbitrary-length passphrase into a 32-byte AES-256 key."""
    return hashlib.sha256(key.encode("utf-8")).digest()


class AESGCMCipher:
    """AES-256-GCM authenticated encryption (recommended).

    Output format: ``base64(nonce[12] + tag[16] + ciphertext)``.
    """

    NONCE_SIZE = 12
    TAG_SIZE = 16

    def __init__(self, key: str):
        self.key = _derive_key(key)

    def encrypt(self, plaintext: str, associated_data: Optional[str] = None) -> str:
        """Encrypt *plaintext*; returns a base64 token."""
        nonce = get_random_bytes(self.NONCE_SIZE)
        cipher = AES.new(self.key, AES.MODE_GCM, nonce=nonce)
        if associated_data is not None:
            cipher.update(associated_data.encode("utf-8"))
        ciphertext, tag = cipher.encrypt_and_digest(plaintext.encode("utf-8"))
        return base64.b64encode(nonce + tag + ciphertext).decode("ascii")

    def decrypt(self, token: str, associated_data: Optional[str] = None) -> str:
        """Decrypt a token produced by ``encrypt()``.

        Raises:
            ValueError: when the token was modified, truncated, encrypted with
                another key, or the associated data does not match.
        """
        raw = base64.b64decode(token)
        if len(raw) < self.NONCE_SIZE + self.TAG_SIZE:
            raise ValueError("Ciphertext is too short")
        nonce = raw[: self.NONCE_SIZE]
        tag = raw[self.NONCE_SIZE: self.NONCE_SIZE + self.TAG_SIZE]
        cipher = AES.new(self.key, AES.MODE_GCM, nonce=nonce)
        if associated_data is not None:
            cipher.update(associated_data.encode("utf-8"))
        plaintext = cipher.decrypt_and_verify(raw[self.NONCE_SIZE + self.TAG_SIZE:], tag)
        return plaintext.decode("utf-8")


class AESCipher:
    """AES-256-CBC encryption with PKCS7 padding (legacy — prefer ``AESGCMCipher``).

    CBC does not detect tampering. Keep using this class to read existing
    data; encrypt new data with ``AESGCMCipher``.
    """

    BLOCK_SIZE = 16

    def __init__(self, key: str):
        self.key = _derive_key(key)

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
