from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator

from api.dependencies import get_current_user, get_deposit_repo
from api.domain.deposit import Deposit
from api.domain.user import User
from api.repositories.deposit_repo import AbstractDepositRepository

router = APIRouter(prefix="/deposits", tags=["deposits"])


class DepositRequest(BaseModel):
    usdt_amount: Decimal

    @field_validator("usdt_amount")
    @classmethod
    def must_be_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v


@router.post("", status_code=status.HTTP_201_CREATED)
async def request_deposit(
    body:         DepositRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
) -> dict:
    deposit = Deposit(user_id=current_user.id, usdt_amount=body.usdt_amount)
    await deposit_repo.save(deposit)
    return {
        "id":          str(deposit.id),
        "usdt_amount": str(deposit.usdt_amount),
        "status":      deposit.status.value,
        "created_at":  deposit.created_at.isoformat(),
    }


@router.get("")
async def list_deposits(
    current_user: Annotated[User, Depends(get_current_user)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    deposits = await deposit_repo.list_by_user(current_user.id, offset=offset, limit=limit)
    return [
        {
            "id":           str(d.id),
            "usdt_amount":  str(d.usdt_amount),
            "status":       d.status.value,
            "units_issued": str(d.units_issued) if d.units_issued is not None else None,
            "confirmed_at": d.confirmed_at.isoformat() if d.confirmed_at else None,
            "created_at":   d.created_at.isoformat(),
        }
        for d in deposits
    ]
