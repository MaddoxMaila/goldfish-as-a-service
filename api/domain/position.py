from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass
class OpenPosition:
    bot_trade_id: str
    symbol:       str
    side:         str       # "LONG" | "SHORT"
    entry_price:  Decimal
    amount:       Decimal
    leverage:     int
    margin_usdt:  Decimal
    opened_at:    datetime
    id:           UUID     = field(default_factory=uuid4)
    received_at:  datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def notional_usdt(self) -> Decimal:
        return self.margin_usdt * self.leverage
