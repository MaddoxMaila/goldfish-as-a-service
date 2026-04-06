from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4


@dataclass
class HighWaterMark:
    user_id:         UUID
    hwm_nav_per_unit: Decimal
    id:              UUID     = field(default_factory=uuid4)
    updated_at:      datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def update(self, new_nav: Decimal) -> None:
        if new_nav > self.hwm_nav_per_unit:
            self.hwm_nav_per_unit = new_nav
            self.updated_at       = datetime.now(timezone.utc)

    def gain_above_hwm(self, current_nav: Decimal) -> Decimal:
        """Returns how much NAV has grown above the high water mark."""
        return max(Decimal("0"), current_nav - self.hwm_nav_per_unit)


@dataclass
class PerformanceFeeAccrual:
    user_id:          UUID
    units_charged:    Decimal
    nav_per_unit:     Decimal
    usdt_value:       Decimal
    period_start_nav: Decimal
    period_end_nav:   Decimal
    id:               UUID     = field(default_factory=uuid4)
    created_at:       datetime = field(default_factory=lambda: datetime.now(timezone.utc))
