import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from passlib.context import CryptContext

from app.config import get_settings

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def generate_api_key() -> tuple[str, str]:
    raw_key = f"{settings.api_key_prefix}{secrets.token_urlsafe(48)}"
    return raw_key, hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    expected = hashlib.sha256(raw_key.encode("utf-8")).digest()
    actual = bytes.fromhex(stored_hash)
    return hmac.compare_digest(expected, actual)


def expires_in(days: int) -> datetime:
    return datetime.now(UTC) + timedelta(days=days)


def new_correlation_id() -> str:
    return str(uuid4())
