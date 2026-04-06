from __future__ import annotations
from datetime import datetime, timedelta, timezone

from api.domain.trade import PlatformTrade
from api.infrastructure.security import verify_webhook_signature
from api.repositories.trade_repo import AbstractTradeRepository
from api.schemas.webhook import TradeClosedPayload


class WebhookAuthError(Exception):
    pass


class DuplicateTradeError(Exception):
    pass


class TradeIngestionService:
    REPLAY_WINDOW_MINUTES = 5

    def __init__(self, trade_repo: AbstractTradeRepository) -> None:
        self._trades = trade_repo

    async def ingest(self, body: bytes, signature: str) -> PlatformTrade:
        # 1. Verify HMAC signature
        if not verify_webhook_signature(body, signature):
            raise WebhookAuthError("Invalid webhook signature")

        # 2. Parse and validate payload
        payload = TradeClosedPayload.model_validate_json(body)

        # 3. Replay attack: reject old timestamps
        now = datetime.now(timezone.utc)
        age = now - payload.closed_at.replace(tzinfo=timezone.utc)
        if age > timedelta(minutes=self.REPLAY_WINDOW_MINUTES):
            raise WebhookAuthError(
                f"Webhook replay rejected: closed_at is {age.seconds}s old"
            )

        # 4. Idempotency: do not double-count the same trade
        existing = await self._trades.get_by_bot_trade_id(payload.bot_trade_id)
        if existing:
            raise DuplicateTradeError(f"Trade {payload.bot_trade_id} already ingested")

        # 5. Persist
        trade = PlatformTrade(
            bot_trade_id=payload.bot_trade_id,
            symbol=payload.symbol,
            side=payload.side,
            entry_price=payload.entry_price,
            exit_price=payload.exit_price,
            amount=payload.amount,
            leverage=payload.leverage,
            margin_usdt=payload.margin_usdt,
            pnl_cash_net=payload.pnl_cash_net,
            fees_paid_usdt=payload.fees_paid_usdt,
            exit_reason=payload.exit_reason,
            opened_at=payload.opened_at,
            closed_at=payload.closed_at,
        )
        return await self._trades.save(trade)
