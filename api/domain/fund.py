from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


class NAVEventType(str, Enum):
    GENESIS    = "genesis"
    TRADE      = "trade"
    DEPOSIT    = "deposit"
    WITHDRAWAL = "withdrawal"
    FEE        = "fee"


@dataclass
class NAVRecord:
    nav_per_unit:    Decimal
    total_pool_usdt: Decimal
    total_units:     Decimal
    event_type:      NAVEventType
    triggering_trade_id: UUID | None = None
    id:              UUID     = field(default_factory=uuid4)
    created_at:      datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_genesis(self) -> bool:
        return self.event_type == NAVEventType.GENESIS

    def user_value(self, units: Decimal) -> Decimal:
        """Calculate USDT value for a given number of units at this NAV."""
        return units * self.nav_per_unit
