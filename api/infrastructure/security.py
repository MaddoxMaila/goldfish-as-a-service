from __future__ import annotations
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import bcrypt
import jwt

from api.config import settings


# ── Password hashing ──────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


# ── JWT ───────────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(user_id: UUID, role: str) -> str:
    payload = {
        "sub":  str(user_id),
        "role": role,
        "jti":  str(uuid4()),
        "type": "access",
        "iat":  _now(),
        "exp":  _now() + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: UUID) -> tuple[str, str]:
    """Returns (token, jti). Store jti to support revocation."""
    jti = str(uuid4())
    payload = {
        "sub":  str(user_id),
        "jti":  jti,
        "type": "refresh",
        "iat":  _now(),
        "exp":  _now() + timedelta(days=settings.refresh_token_expire_days),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm), jti


def decode_token(token: str) -> dict:
    """Raises jwt.InvalidTokenError on any validation failure."""
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )


# ── Webhook HMAC ──────────────────────────────────────────────────────────────

def sign_webhook(body: bytes) -> str:
    """Create HMAC-SHA256 signature for a webhook payload."""
    return hmac.new(
        settings.webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    """Constant-time comparison — immune to timing attacks."""
    expected = sign_webhook(body)
    return hmac.compare_digest(expected, signature)


# ── Secure random helpers ─────────────────────────────────────────────────────

def generate_secret(nbytes: int = 32) -> str:
    return secrets.token_hex(nbytes)
