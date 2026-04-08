import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.dependencies import get_trade_repo
from api.infrastructure.database import get_db
from api.infrastructure.redis_client import publish_log_line, publish_positions_update
from api.infrastructure.security import verify_webhook_signature
from api.repositories.sql_repos import SQLOpenPositionRepository
from api.repositories.trade_repo import AbstractTradeRepository
from api.domain.position import OpenPosition
from api.schemas.webhook import PositionSyncPayload, TradeOpenedPayload
from api.services.trade_ingestion_service import (
    DuplicateTradeError,
    TradeIngestionService,
    WebhookAuthError,
)
from api.tasks.nav_tasks import recalculate_nav_after_trade
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/webhook", tags=["webhook"])


def get_ingestion_service(
    trade_repo: Annotated[AbstractTradeRepository, Depends(get_trade_repo)],
) -> TradeIngestionService:
    return TradeIngestionService(trade_repo)


@router.post("/trade-opened", status_code=status.HTTP_202_ACCEPTED)
async def trade_opened(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    body = await request.body()
    sig  = request.headers.get("X-Webhook-Secret", "")

    if not verify_webhook_signature(body, sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    payload = TradeOpenedPayload.model_validate_json(body)
    repo    = SQLOpenPositionRepository(session)

    existing = await repo.get_by_bot_trade_id(payload.bot_trade_id)
    if existing:
        return {"status": "duplicate", "accepted": True}

    pos = OpenPosition(
        bot_trade_id=payload.bot_trade_id,
        symbol=payload.symbol,
        side=payload.side,
        entry_price=payload.entry_price,
        amount=payload.amount,
        leverage=payload.leverage,
        margin_usdt=payload.margin_usdt,
        opened_at=payload.opened_at,
    )
    await repo.save(pos)
    await publish_positions_update()
    return {"status": "accepted", "position_id": str(pos.id)}


@router.post("/trade-closed", status_code=status.HTTP_202_ACCEPTED)
async def trade_closed(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
    ingestion_svc: Annotated[TradeIngestionService, Depends(get_ingestion_service)],
) -> dict:
    body = await request.body()
    sig  = request.headers.get("X-Webhook-Secret", "")

    try:
        trade = await ingestion_svc.ingest(body, sig)
    except WebhookAuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except DuplicateTradeError:
        return {"status": "duplicate", "accepted": True}

    # Remove from open positions (best-effort — bot may not have sent trade-opened)
    pos_repo = SQLOpenPositionRepository(session)
    await pos_repo.delete_by_bot_trade_id(trade.bot_trade_id)

    await publish_positions_update()   # position removed — notify clients immediately
    recalculate_nav_after_trade.delay(str(trade.id))
    return {"status": "accepted", "trade_id": str(trade.id)}


@router.post("/positions-sync", status_code=status.HTTP_202_ACCEPTED)
async def positions_sync(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """
    Full replacement of the open_positions table.
    The bot calls this on startup and after every tick so the platform
    always reflects the bot's authoritative state — even after a restart
    where individual trade-opened/trade-closed webhooks were missed.
    """
    body = await request.body()
    sig  = request.headers.get("X-Webhook-Secret", "")

    if not verify_webhook_signature(body, sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    payload = PositionSyncPayload.model_validate_json(body)
    repo    = SQLOpenPositionRepository(session)

    # Delete everything, then bulk-insert the authoritative list
    await session.execute(__import__("sqlalchemy").text("DELETE FROM open_positions"))
    for p in payload.positions:
        pos = OpenPosition(
            bot_trade_id=p.bot_trade_id,
            symbol=p.symbol,
            side=p.side,
            entry_price=p.entry_price,
            amount=p.amount,
            leverage=p.leverage,
            margin_usdt=p.margin_usdt,
            opened_at=p.opened_at,
        )
        await session.execute(
            __import__("sqlalchemy").text("""
                INSERT INTO open_positions
                    (id, bot_trade_id, symbol, side, entry_price, amount, leverage, margin_usdt, opened_at, received_at)
                VALUES
                    (:id, :bot_trade_id, :symbol, :side, :entry_price, :amount, :leverage, :margin_usdt, :opened_at, now())
                ON CONFLICT (bot_trade_id) DO NOTHING
            """),
            {
                "id":           str(pos.id),
                "bot_trade_id": pos.bot_trade_id,
                "symbol":       pos.symbol,
                "side":         pos.side,
                "entry_price":  str(pos.entry_price),
                "amount":       str(pos.amount),
                "leverage":     pos.leverage,
                "margin_usdt":  str(pos.margin_usdt),
                "opened_at":    pos.opened_at,
            },
        )
    await session.commit()
    await publish_positions_update()
    return {"status": "synced", "count": len(payload.positions)}


@router.post("/log", status_code=status.HTTP_202_ACCEPTED)
async def receive_log(request: Request) -> dict:
    """Receive a log line from the bot and broadcast it to /ws/logs clients."""
    body = await request.body()
    sig  = request.headers.get("X-Webhook-Secret", "")

    if not verify_webhook_signature(body, sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    try:
        payload = json.loads(body)
        await publish_log_line(
            level=str(payload.get("level", "INFO")),
            logger=str(payload.get("logger", "bot")),
            message=str(payload.get("message", "")),
        )
    except Exception:
        pass  # Best-effort — never 500 on a log line

    return {"status": "ok"}
