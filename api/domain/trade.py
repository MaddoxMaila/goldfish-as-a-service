from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass
class PlatformTrade:
    """Mirrors the bot's FuturesTrade. Immutable once persisted."""
    bot_trade_id:   str       # idempotency key — sha256(symbol+opened_at+closed_at)
    symbol:         str
    side:           str       # "LONG" | "SHORT"
    entry_price:    Decimal
    exit_price:     Decimal
    amount:         Decimal
    leverage:       int
    margin_usdt:    Decimal
    pnl_cash_net:   Decimal   # net profit/loss after fees (what changes the pool)
    fees_paid_usdt: Decimal
    exit_reason:    str
    opened_at:      datetime
    closed_at:      datetime
    id:             UUID     = field(default_factory=uuid4)
    received_at:    datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_winner(self) -> bool:
        return self.pnl_cash_net > 0

    @property
    def pnl_pct(self) -> Decimal:
        if self.margin_usdt == 0:
            return Decimal("0")
        return (self.pnl_cash_net / self.margin_usdt) * 100
