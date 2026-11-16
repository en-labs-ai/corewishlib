"""
Password hashing helpers based on PBKDF2-HMAC-SHA256.
"""

import base64
import hashlib
import hmac
import os


class PasswordHasher:
    """Hash and verify passwords without third-party password libraries.

    The default work factor follows the OWASP recommendation for
    PBKDF2-HMAC-SHA256 (600,000 iterations). Hashes created with an older
    work factor still verify; ``needs_rehash()`` flags them so they can be
    upgraded on the next successful login.
    """

    ALGORITHM = "pbkdf2_sha256"

    def __init__(self, iterations: int = 600000, salt_size: int = 16):
        self.iterations = iterations
        self.salt_size = salt_size

    def hash_password(self, password: str) -> str:
        salt = os.urandom(self.salt_size)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            self.iterations,
        )
        salt_b64 = base64.b64encode(salt).decode("ascii")
        digest_b64 = base64.b64encode(digest).decode("ascii")
        return f"{self.ALGORITHM}${self.iterations}${salt_b64}${digest_b64}"

    def verify_password(self, password: str, hashed_password: str) -> bool:
        try:
            algorithm, iterations, salt_b64, digest_b64 = hashed_password.split("$", 3)
            if algorithm != self.ALGORITHM:
                return False

            salt = base64.b64decode(salt_b64.encode("ascii"))
            expected_digest = base64.b64decode(digest_b64.encode("ascii"))
            actual_digest = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                int(iterations),
            )
            return hmac.compare_digest(actual_digest, expected_digest)
        except Exception:
            return False

    def needs_rehash(self, hashed_password: str) -> bool:
        try:
            algorithm, iterations, _, _ = hashed_password.split("$", 3)
            return algorithm != self.ALGORITHM or int(iterations) != self.iterations
        except Exception:
            return True
