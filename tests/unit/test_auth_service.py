"""Unit tests for AuthService — no DB, no HTTP, no Redis."""
import pytest
from uuid import uuid4

from api.domain.user import UserStatus
from api.infrastructure import security
from api.repositories.user_repo import InMemoryUserRepository
from api.services.auth_service import (
    AuthService,
    AuthError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    UserNotActiveError,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def user_repo():
    return InMemoryUserRepository()


@pytest.fixture
def blacklist_store():
    return {}


@pytest.fixture
def service(user_repo, blacklist_store):
    async def blacklist(jti, expires_at):
        blacklist_store[jti] = expires_at

    async def is_blacklisted(jti):
        return jti in blacklist_store

    return AuthService(
        user_repo=user_repo,
        blacklist_fn=blacklist,
        is_blacklisted_fn=is_blacklisted,
    )


# ── Registration tests ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_creates_user(service, user_repo):
    user = await service.register("alice@example.com", "secret123")
    assert user.email == "alice@example.com"
    assert user.hashed_pw != "secret123"  # must be hashed
    stored = await user_repo.get_by_email("alice@example.com")
    assert stored is not None


@pytest.mark.asyncio
async def test_register_lowercases_email(service):
    user = await service.register("ALICE@EXAMPLE.COM", "secret123")
    assert user.email == "alice@example.com"


@pytest.mark.asyncio
async def test_register_duplicate_email_raises(service):
    await service.register("alice@example.com", "secret123")
    with pytest.raises(EmailAlreadyExistsError):
        await service.register("alice@example.com", "another")


# ── Login tests ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_login_returns_token_pair(service):
    await service.register("alice@example.com", "secret123")
    pair = await service.login("alice@example.com", "secret123")
    assert pair.access_token
    assert pair.refresh_token
    assert pair.token_type == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password_raises(service):
    await service.register("alice@example.com", "secret123")
    with pytest.raises(InvalidCredentialsError):
        await service.login("alice@example.com", "wrongpassword")


@pytest.mark.asyncio
async def test_login_unknown_email_raises(service):
    with pytest.raises(InvalidCredentialsError):
        await service.login("nobody@example.com", "secret123")


@pytest.mark.asyncio
async def test_login_suspended_user_raises(service, user_repo):
    user = await service.register("alice@example.com", "secret123")
    user.suspend()
    await user_repo.save(user)
    with pytest.raises(UserNotActiveError):
        await service.login("alice@example.com", "secret123")


# ── Token refresh tests ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_refresh_returns_new_tokens(service):
    await service.register("alice@example.com", "secret123")
    pair1 = await service.login("alice@example.com", "secret123")
    pair2 = await service.refresh(pair1.refresh_token)
    assert pair2.access_token
    assert pair2.refresh_token != pair1.refresh_token  # rotated


@pytest.mark.asyncio
async def test_refresh_revoked_token_raises(service, blacklist_store):
    await service.register("alice@example.com", "secret123")
    pair = await service.login("alice@example.com", "secret123")
    await service.logout(pair.refresh_token)
    with pytest.raises(AuthError):
        await service.refresh(pair.refresh_token)


@pytest.mark.asyncio
async def test_refresh_with_access_token_raises(service):
    await service.register("alice@example.com", "secret123")
    pair = await service.login("alice@example.com", "secret123")
    with pytest.raises(AuthError):
        await service.refresh(pair.access_token)


# ── Change password tests ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_change_password_works(service):
    user = await service.register("alice@example.com", "secret123")
    await service.change_password(user.id, "secret123", "newpassword")
    pair = await service.login("alice@example.com", "newpassword")
    assert pair.access_token


@pytest.mark.asyncio
async def test_change_password_wrong_old_raises(service):
    user = await service.register("alice@example.com", "secret123")
    with pytest.raises(InvalidCredentialsError):
        await service.change_password(user.id, "wrongold", "newpassword")


# ── Token validation tests ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_validate_access_token_returns_user(service):
    user = await service.register("alice@example.com", "secret123")
    pair = await service.login("alice@example.com", "secret123")
    validated = await service.validate_access_token(pair.access_token)
    assert validated.id == user.id


@pytest.mark.asyncio
async def test_validate_garbage_token_raises(service):
    with pytest.raises(AuthError):
        await service.validate_access_token("not.a.token")
