from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator

from api.dependencies import get_current_user, get_holding_repo, get_nav_repo, get_withdrawal_repo
from api.domain.user import User
from api.domain.withdrawal import WithdrawalRequest
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository

router = APIRouter(prefix="/withdrawals", tags=["withdrawals"])


class WithdrawalRequestBody(BaseModel):
    units_requested: Decimal

    @field_validator("units_requested")
    @classmethod
    def must_be_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Units must be positive")
        return v


@router.post("", status_code=status.HTTP_201_CREATED)
async def request_withdrawal(
    body:            WithdrawalRequestBody,
    current_user:    Annotated[User, Depends(get_current_user)],
    holding_repo:    Annotated[AbstractHoldingRepository,    Depends(get_holding_repo)],
    nav_repo:        Annotated[AbstractNAVRepository,        Depends(get_nav_repo)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
) -> dict:
    holding = await holding_repo.get_by_user(current_user.id)
    available = holding.units if holding else Decimal("0")

    if body.units_requested > available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient units: requested {body.units_requested}, available {available}",
        )

    nav = await nav_repo.get_latest()
    nav_per_unit = nav.nav_per_unit if nav else Decimal("1")
    usdt_estimate = (body.units_requested * nav_per_unit).quantize(Decimal("0.01"))

    wr = WithdrawalRequest(
        user_id=current_user.id,
        units_requested=body.units_requested,
        usdt_estimate=usdt_estimate,
        nav_per_unit_at_request=nav_per_unit,
    )
    await withdrawal_repo.save(wr)
    return {
        "id":               str(wr.id),
        "units_requested":  str(wr.units_requested),
        "usdt_estimate":    str(wr.usdt_estimate),
        "status":           wr.status.value,
        "created_at":       wr.created_at.isoformat(),
    }


@router.get("")
async def list_withdrawals(
    current_user:    Annotated[User, Depends(get_current_user)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    wrs = await withdrawal_repo.list_by_user(current_user.id, offset=offset, limit=limit)
    return [
        {
            "id":              str(w.id),
            "units_requested": str(w.units_requested),
            "usdt_estimate":   str(w.usdt_estimate),
            "usdt_paid":       str(w.usdt_paid) if w.usdt_paid is not None else None,
            "status":          w.status.value,
            "created_at":      w.created_at.isoformat(),
            "processed_at":    w.processed_at.isoformat() if w.processed_at else None,
        }
        for w in wrs
    ]
