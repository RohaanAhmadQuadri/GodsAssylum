from __future__ import annotations

import argon2
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError

# Use Argon2id — the most secure variant (resistant to both side-channel and GPU attacks)
_ph = PasswordHasher(
    time_cost=3,       # number of iterations
    memory_cost=65536, # 64 MB
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=argon2.low_level.Type.ID,
)


def hash_password(plain: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """
    Verify a plaintext password against an Argon2id hash.
    Returns True on match, False on mismatch or error.
    """
    try:
        return _ph.verify(hashed, plain)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(hashed: str) -> bool:
    """Check if a stored hash should be rehashed (e.g. params changed)."""
    return _ph.check_needs_rehash(hashed)
