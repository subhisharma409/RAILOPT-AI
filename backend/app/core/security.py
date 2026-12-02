"""Security and authentication foundation for RailOpt AI.

Phase 1 provides the architectural boundaries, hashing interfaces, and RBAC abstractions
to be activated in subsequent authentication phases.
"""

import hashlib
import hmac
import os
import secrets
from typing import Optional
from backend.app.core.config import settings


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    """Hashes a password using PBKDF2-HMAC-SHA256 with 100,000 iterations."""
    if salt is None:
        salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return f"{salt.hex()}:{key.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against a stored PBKDF2 hash."""
    try:
        salt_hex, key_hex = hashed_password.split(":")
        salt = bytes.fromhex(salt_hex)
        expected_key = bytes.fromhex(key_hex)
        new_key = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, 100000)
        return hmac.compare_digest(new_key, expected_key)
    except Exception:
        return False


def generate_secure_token(nbytes: int = 32) -> str:
    """Generates a secure random hexadecimal token."""
    return secrets.token_hex(nbytes)
