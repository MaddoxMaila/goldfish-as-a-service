"""
Public endpoints — no authentication required.

These are intentionally read-only and expose only aggregate/anonymised data
so anyone can verify the fund's activity and capital without an account.
"""
from __future__ import annotations

import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, Query

from api.infrastructure.database import get_db
from api.repositories.sql_repos import SQLNAVRepository, SQLOpenPositionRepository
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger("platform")

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/stats")
async def fund_stats(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """Live fund overview: NAV, pool value, trading performance."""
    from sqlalchemy import text as _text

    nav = await SQLNAVRepository(session).get_latest()

    # Trading performance from platform_trades (always available)
    from datetime import date
    today = date.today().isoformat()

    row = (await session.execute(_text("""
        SELECT
            COUNT(*)                                                          AS total_trades,
            COALESCE(SUM(CASE WHEN pnl_cash_net > 0 THEN 1 ELSE 0 END), 0)  AS wins,
            COALESCE(SUM(pnl_cash_net), 0)                                   AS total_pnl_usdt,
            COALESCE(SUM(CASE WHEN closed_at::date = CURRENT_DATE
                              THEN pnl_cash_net ELSE 0 END), 0)              AS today_pnl_usdt,
            COALESCE(COUNT(CASE WHEN closed_at::date = CURRENT_DATE
                               THEN 1 END), 0)                               AS today_trades,
            COALESCE(MAX(pnl_cash_net), 0)                                   AS best_trade_usdt,
            COALESCE(MIN(pnl_cash_net), 0)                                   AS worst_trade_usdt
        FROM platform_trades
    """))).mappings().first()

    total_trades     = int(row["total_trades"]    or 0)
    wins             = int(row["wins"]            or 0)
    total_pnl_usdt   = float(row["total_pnl_usdt"]   or 0)
    today_pnl_usdt   = float(row["today_pnl_usdt"]   or 0)
    today_trades     = int(row["today_trades"]    or 0)
    best_trade_usdt  = float(row["best_trade_usdt"]  or 0)
    worst_trade_usdt = float(row["worst_trade_usdt"] or 0)

    win_rate     = round(wins / total_trades * 100, 1) if total_trades > 0 else 0.0
    avg_trade    = round(total_pnl_usdt / total_trades, 2) if total_trades > 0 else 0.0

    return {
        "nav_per_unit":        str(nav.nav_per_unit)    if nav else "1.00000000",
        "total_pool_usdt":     str(nav.total_pool_usdt) if nav else "0.00",
        "total_units":         str(nav.total_units)     if nav else "0.00000000",
        "last_updated":        nav.created_at.isoformat() if nav else None,
        "total_trades":        total_trades,
        "win_rate":            win_rate,
        "total_pnl_usdt":      round(total_pnl_usdt, 2),
        "today_pnl_usdt":      round(today_pnl_usdt, 2),
        "today_trades":        today_trades,
        "avg_trade_usdt":      avg_trade,
        "best_trade_usdt":     round(best_trade_usdt, 2),
        "worst_trade_usdt":    round(worst_trade_usdt, 2),
    }


@router.get("/prices")
async def current_prices(
    symbols: str = Query(..., description="Comma-separated list of symbols, e.g. BTCUSDT,ETHUSDT"),
) -> dict[str, str]:
    """
    Proxy to Binance USDM futures public ticker — returns {SYMBOL: price} map.
    No API key required. Used by the dashboard to calculate unrealized PnL.
    """
    symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not symbol_list:
        return {}

    prices: dict[str, str] = {}
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                "https://fapi.binance.com/fapi/v1/ticker/price",
            )
            resp.raise_for_status()
            for item in resp.json():
                if item["symbol"] in symbol_list:
                    prices[item["symbol"]] = item["price"]
    except Exception as exc:
        log.warning(f"Price fetch failed: {exc}")

    return prices


@router.get("/open-trades")
async def open_trades(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[dict]:
    """All currently open bot positions — visible without login."""
    positions = await SQLOpenPositionRepository(session).list_all()
    return [
        {
            "symbol":      p.symbol,
            "side":        p.side,
            "entry_price": str(p.entry_price),
            "leverage":    p.leverage,
            "margin_usdt": str(p.margin_usdt),
            "notional_usdt": str(p.notional_usdt),
            "opened_at":   p.opened_at.isoformat(),
        }
        for p in positions
    ]
