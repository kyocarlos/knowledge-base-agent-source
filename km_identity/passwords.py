"""Password hashing and rules for the identity service."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

MIN_LENGTH, MAX_LENGTH = 12, 256
# No look-alike characters: a temporary password is read aloud or typed from a note.
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt$16384$8$1${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt, expected = encoded.split("$", 5)
        if scheme != "scrypt" or len(password) > MAX_LENGTH:
            return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=_unb64(salt), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(actual, _unb64(expected))
    except (ValueError, TypeError):
        return False


# Verified for unknown accounts, so the response time does not tell whether an account exists.
DUMMY_HASH = hash_password(secrets.token_urlsafe(24))


def temporary_password() -> str:
    return "-".join("".join(secrets.choice(_ALPHABET) for _ in range(5)) for _ in range(4))


def password_problem(password: str, account: str) -> str | None:
    """Return the reason a new password is refused, or None."""
    if len(password) < MIN_LENGTH:
        return f"新密碼至少需要 {MIN_LENGTH} 個字元。"
    if len(password) > MAX_LENGTH:
        return f"新密碼不可超過 {MAX_LENGTH} 個字元。"
    if account.lower() in password.lower():
        return "新密碼不可包含帳號。"
    if len(set(password)) < 5:
        return "新密碼的字元變化太少。"
    return None
