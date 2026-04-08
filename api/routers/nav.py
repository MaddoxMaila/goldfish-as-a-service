from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends

from api.dependencies import get_current_user, get_nav_repo
from api.domain.user import User
from api.repositories.nav_repo import AbstractNAVRepository

router = APIRouter(prefix="/nav", tags=["nav"])


@router.get("/current")
async def nav_current(
    _: Annotated[User, Depends(get_current_user)],
    nav_repo: Annotated[AbstractNAVRepository, Depends(get_nav_repo)],
) -> dict:
    record = await nav_repo.get_latest()
    if not record:
        return {"nav_per_unit": "1.00000000", "total_pool_usdt": "0", "total_units": "0", "timestamp": None}
    return {
        "nav_per_unit":    str(record.nav_per_unit),
        "total_pool_usdt": str(record.total_pool_usdt),
        "total_units":     str(record.total_units),
        "timestamp":       record.created_at.isoformat(),
    }


@router.get("/history")
async def nav_history(
    _: Annotated[User, Depends(get_current_user)],
    nav_repo: Annotated[AbstractNAVRepository, Depends(get_nav_repo)],
    days: int = 90,
) -> list[dict]:
    to_dt   = datetime.now(timezone.utc)
    from_dt = to_dt - timedelta(days=days)
    records = await nav_repo.list_history(from_dt, to_dt)
    return [
        {
            "nav_per_unit":    str(r.nav_per_unit),
            "total_pool_usdt": str(r.total_pool_usdt),
            "timestamp":       r.created_at.isoformat(),
        }
        for r in records
    ]
