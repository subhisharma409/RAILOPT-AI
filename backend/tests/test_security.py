"""Tests for password hashing and security token utility functions."""

from backend.app.core.security import hash_password, verify_password, generate_secure_token


def test_hash_and_verify_password():
    pwd = "RailOptSecretPassword2026!"
    hashed = hash_password(pwd)
    assert ":" in hashed
    assert verify_password(pwd, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False


def test_generate_secure_token():
    token1 = generate_secure_token(16)
    token2 = generate_secure_token(16)
    assert len(token1) == 32  # 16 bytes = 32 hex chars
    assert token1 != token2
