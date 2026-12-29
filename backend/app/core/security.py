import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Optional, Any
from jose import jwt, JWTError
from app.core.config import settings

def _legacy_sha256_hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def is_legacy_password_hash(hashed_password: str) -> bool:
    """Identify hashes written by versions that fell back to unsalted SHA-256."""
    return len(hashed_password) == 64 and all(char in "0123456789abcdef" for char in hashed_password.lower())


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if is_legacy_password_hash(hashed_password):
        # Support existing local accounts once, then upgrade their hash at login.
        return hmac.compare_digest(_legacy_sha256_hash(plain_password), hashed_password)

    try:
        import bcrypt
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ImportError, ValueError):
        return False

def get_password_hash(password: str) -> str:
    try:
        import bcrypt
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except ImportError as exc:
        raise RuntimeError("bcrypt is required for secure password storage") from exc

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None
