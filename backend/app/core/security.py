import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

_PREFIX = "scrypt$"
_PARAMS = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_PARAMS)
    return f"{_PREFIX}{salt.hex()}${digest.hex()}"


def is_hashed(stored: str) -> bool:
    return stored.startswith(_PREFIX)


def constant_time_equals(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode(), right.encode())


def verify_password(password: str, stored: str) -> bool:
    """Accepts hashed values and, for old rows, plain text."""
    if not is_hashed(stored):
        return constant_time_equals(password, stored)
    try:
        _, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), **_PARAMS)
    except ValueError:
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def create_token(claims: dict, secret: str, days: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(days=days)
    return jwt.encode(
        {**claims, "exp": expires, "jti": secrets.token_urlsafe(24)},
        secret,
        algorithm="HS256",
    )


def decode_token(token: str, secret: str) -> dict | None:
    try:
        return jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
