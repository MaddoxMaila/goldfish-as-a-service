from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt

from api.config import settings
from api.domain.user import User, UserRole, UserStatus
from api.infrastructure import security
from api.repositories.user_repo import AbstractUserRepository


class AuthError(Exception):
    """Base for auth failures surfaced to the router as 401/403."""


class InvalidCredentialsError(AuthError):
    pass


class UserNotActiveError(AuthError):
    pass


class EmailAlreadyExistsError(AuthError):
    pass


@dataclass
class TokenPair:
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"


class AuthService:
    def __init__(
        self,
        user_repo: AbstractUserRepository,
        blacklist_fn=None,       # async fn(jti, expires_at) → None
        is_blacklisted_fn=None,  # async fn(jti) → bool
    ) -> None:
        self._users          = user_repo
        self._blacklist      = blacklist_fn
        self._is_blacklisted = is_blacklisted_fn

    # ── Registration ──────────────────────────────────────────────────────────

    async def register(self, email: str, password: str) -> User:
        email = email.lower().strip()
        if await self._users.get_by_email(email):
            raise EmailAlreadyExistsError(f"Email already registered: {email}")
        user = User(
            email=email,
            hashed_pw=security.hash_password(password),
        )
        return await self._users.save(user)

    # ── Login ─────────────────────────────────────────────────────────────────

    async def login(self, email: str, password: str) -> TokenPair:
        user = await self._users.get_by_email(email.lower().strip())
        if not user or not security.verify_password(password, user.hashed_pw):
            raise InvalidCredentialsError("Invalid email or password")
        if not user.is_active():
            raise UserNotActiveError("Account is not active")
        return self._issue_tokens(user)

    # ── Token refresh ─────────────────────────────────────────────────────────

    async def refresh(self, refresh_token: str) -> TokenPair:
        try:
            payload = security.decode_token(refresh_token)
        except jwt.InvalidTokenError as exc:
            raise AuthError("Invalid refresh token") from exc

        if payload.get("type") != "refresh":
            raise AuthError("Not a refresh token")

        jti = payload.get("jti")
        if self._is_blacklisted and await self._is_blacklisted(jti):
            raise AuthError("Token has been revoked")

        user = await self._users.get(UUID(payload["sub"]))
        if not user or not user.is_active():
            raise AuthError("User not found or inactive")

        # Rotate: blacklist old token, issue new pair
        if self._blacklist and jti:
            exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
            await self._blacklist(jti, exp)

        return self._issue_tokens(user)

    # ── Logout ────────────────────────────────────────────────────────────────

    async def logout(self, refresh_token: str) -> None:
        try:
            payload = security.decode_token(refresh_token)
            jti     = payload.get("jti")
            exp     = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
            if self._blacklist and jti:
                await self._blacklist(jti, exp)
        except jwt.InvalidTokenError:
            pass  # already expired or invalid — nothing to revoke

    # ── Password change ───────────────────────────────────────────────────────

    async def change_password(
        self, user_id: UUID, old_password: str, new_password: str
    ) -> None:
        user = await self._users.get(user_id)
        if not user or not security.verify_password(old_password, user.hashed_pw):
            raise InvalidCredentialsError("Current password is incorrect")
        user.hashed_pw  = security.hash_password(new_password)
        user.updated_at = datetime.now(timezone.utc)
        await self._users.save(user)

    # ── Token validation (used by DI dependency) ──────────────────────────────

    async def validate_access_token(self, token: str) -> User:
        try:
            payload = security.decode_token(token)
        except jwt.InvalidTokenError as exc:
            raise AuthError("Invalid access token") from exc

        if payload.get("type") != "access":
            raise AuthError("Not an access token")

        user = await self._users.get(UUID(payload["sub"]))
        if not user:
            raise AuthError("User not found")
        if not user.is_active():
            raise UserNotActiveError("Account is suspended")
        return user

    # ── Private helpers ───────────────────────────────────────────────────────

    def _issue_tokens(self, user: User) -> TokenPair:
        access  = security.create_access_token(user.id, user.role.value)
        refresh, _ = security.create_refresh_token(user.id)
        return TokenPair(access_token=access, refresh_token=refresh)
