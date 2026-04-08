from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends

from api.dependencies import get_current_user, get_holding_repo, get_nav_repo, get_deposit_repo
from api.domain.deposit import DepositStatus
from api.domain.user import User
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.deposit_repo import AbstractDepositRepository

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("")
async def portfolio(
    current_user: Annotated[User, Depends(get_current_user)],
    holding_repo: Annotated[AbstractHoldingRepository, Depends(get_holding_repo)],
    nav_repo:     Annotated[AbstractNAVRepository,     Depends(get_nav_repo)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
) -> dict:
    holding = await holding_repo.get_by_user(current_user.id)
    nav     = await nav_repo.get_latest()
    units   = holding.units if holding else Decimal("0")

    nav_per_unit = nav.nav_per_unit if nav else Decimal("1")
    current_value = units * nav_per_unit

    # Total deposited = sum of confirmed deposits
    confirmed = await deposit_repo.list_by_user(current_user.id, limit=1000)
    total_deposited = sum(
        (d.usdt_amount for d in confirmed if d.status == DepositStatus.CONFIRMED),
        Decimal("0"),
    )

    net_pnl = current_value - total_deposited
    net_pnl_pct = (
        (net_pnl / total_deposited * 100).quantize(Decimal("0.01"))
        if total_deposited > 0 else Decimal("0")
    )

    return {
        "units":               str(units),
        "current_value_usdt":  str(current_value.quantize(Decimal("0.01"))),
        "total_deposited_usdt": str(total_deposited.quantize(Decimal("0.01"))),
        "net_pnl_usdt":        str(net_pnl.quantize(Decimal("0.01"))),
        "net_pnl_pct":         str(net_pnl_pct),
        "nav_per_unit":        str(nav_per_unit),
    }
