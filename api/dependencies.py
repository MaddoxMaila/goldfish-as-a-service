from __future__ import annotations
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy.ext.asyncio import AsyncSession

from api.domain.user import User, UserRole
from api.infrastructure.database import get_db
from api.infrastructure.redis_client import get_redis, is_token_blacklisted
from api.repositories.deposit_repo import AbstractDepositRepository
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.sql_repos import (
    SQLDepositRepository,
    SQLHoldingRepository,
    SQLNAVRepository,
    SQLTradeRepository,
    SQLUserRepository,
    SQLWithdrawalRepository,
)
from api.repositories.trade_repo import AbstractTradeRepository
from api.repositories.user_repo import AbstractUserRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository
from api.services.auth_service import AuthError, AuthService, UserNotActiveError

_bearer = HTTPBearer(auto_error=False)

# ── Repository factories (overridden in tests via app.dependency_overrides) ───


async def get_user_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractUserRepository:
    return SQLUserRepository(session)


async def get_nav_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractNAVRepository:
    return SQLNAVRepository(session)


async def get_trade_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractTradeRepository:
    return SQLTradeRepository(session)


async def get_holding_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractHoldingRepository:
    return SQLHoldingRepository(session)


async def get_deposit_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractDepositRepository:
    return SQLDepositRepository(session)


async def get_withdrawal_repo(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AbstractWithdrawalRepository:
    return SQLWithdrawalRepository(session)


async def get_auth_service(
    user_repo: Annotated[AbstractUserRepository, Depends(get_user_repo)],
) -> AuthService:
    return AuthService(
        user_repo=user_repo,
        blacklist_fn=_blacklist,
        is_blacklisted_fn=is_token_blacklisted,
    )


async def _blacklist(jti: str, expires_at) -> None:
    from api.infrastructure.redis_client import blacklist_token
    await blacklist_token(jti, expires_at)


# ── Current user dependency ───────────────────────────────────────────────────

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return await auth_service.validate_access_token(credentials.credentials)
    except UserNotActiveError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended")
    except AuthError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_admin_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user
