from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from api.dependencies import get_current_user, get_trade_repo
from api.domain.user import User
from api.repositories.trade_repo import AbstractTradeRepository

router = APIRouter(prefix="/trades", tags=["trades"])


@router.get("")
async def list_trades(
    _: Annotated[User, Depends(get_current_user)],
    trade_repo: Annotated[AbstractTradeRepository, Depends(get_trade_repo)],
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    trades = await trade_repo.list_history(limit=limit, offset=offset)
    return [
        {
            "id":            str(t.id),
            "symbol":        t.symbol,
            "side":          t.side,
            "entry_price":   str(t.entry_price),
            "exit_price":    str(t.exit_price),
            "amount":        str(t.amount),
            "leverage":      t.leverage,
            "margin_usdt":   str(t.margin_usdt),
            "pnl_cash_net":  str(t.pnl_cash_net),
            "fees_paid_usdt": str(t.fees_paid_usdt),
            "exit_reason":   t.exit_reason,
            "opened_at":     t.opened_at.isoformat(),
            "closed_at":     t.closed_at.isoformat(),
        }
        for t in trades
    ]
