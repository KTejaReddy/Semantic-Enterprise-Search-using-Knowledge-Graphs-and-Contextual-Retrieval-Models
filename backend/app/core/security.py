"""Security utilities: password hashing, JWT tokens, API-key encryption.

API keys are encrypted at rest with Fernet (symmetric). The encryption key
is derived from settings.ENCRYPTION_KEY, or auto-generated and persisted to
a local keyfile on first boot when unset (development convenience). In
production, always set ENCRYPTION_KEY explicitly.
"""

import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken
from passlib.context import CryptContext

from app.core.config import BASE_DIR, settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_KEY_FILE = Path(BASE_DIR) / "data" / "encryption.key"


def _load_or_create_fernet() -> Fernet:
    """Load the encryption key from settings or a local keyfile."""
    raw = (settings.ENCRYPTION_KEY or "").strip()
    if raw:
        try:
            return Fernet(raw.encode())
        except Exception:
            # Tolerate a plain 32+ char secret by deriving a key.
            digest = hashlib.sha256(raw.encode()).digest()
            return Fernet(base64.urlsafe_b64encode(digest))

    # Development: auto-generate and persist a key file.
    _KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if _KEY_FILE.exists():
        try:
            return Fernet(_KEY_FILE.read_text().strip().encode())
        except InvalidToken:
            pass
    key = Fernet.generate_key()
    _KEY_FILE.write_text(key.decode())
    return Fernet(key)


_fernet = _load_or_create_fernet()


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# JWT
# ---------------------------------------------------------------------------
def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(subject: str, extra: Optional[Dict[str, Any]] = None) -> str:
    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": _now(),
        "exp": _now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "type": "access",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> str:
    payload = {
        "sub": subject,
        "iat": _now(),
        "exp": _now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


# ---------------------------------------------------------------------------
# API key encryption (Fernet)
# ---------------------------------------------------------------------------
def encrypt_secret(plain: str) -> str:
    return _fernet.encrypt(plain.encode()).decode()


def decrypt_secret(token: str) -> str:
    try:
        return _fernet.decrypt(token.encode()).decode()
    except InvalidToken:
        return ""


def mask_secret(value: str, visible: int = 4) -> str:
    """Return a masked preview of a secret: sk-••••••••wxyz"""
    if not value:
        return ""
    if len(value) <= visible + 2:
        return "•" * len(value)
    return value[:4] + "•" * max(4, len(value) - visible - 4) + value[-visible:]


def random_api_key() -> str:
    return f"sk-{secrets.token_hex(24)}"


# ---------------------------------------------------------------------------
# Random tokens / OTP
# ---------------------------------------------------------------------------
def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)
