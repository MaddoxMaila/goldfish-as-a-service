from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


class LedgerReason(str, Enum):
    DEPOSIT       = "deposit"
    WITHDRAWAL    = "withdrawal"
    FEE_DEDUCTION = "fee_deduction"


@dataclass
class Holding:
    user_id:    UUID
    units:      Decimal  = Decimal("0")
    id:         UUID     = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def mint(self, units: Decimal) -> None:
        if units <= 0:
            raise ValueError(f"Cannot mint non-positive units: {units}")
        self.units     += units
        self.updated_at = datetime.now(timezone.utc)

    def burn(self, units: Decimal) -> None:
        if units <= 0:
            raise ValueError(f"Cannot burn non-positive units: {units}")
        if units > self.units:
            raise ValueError(
                f"Insufficient units: requested {units}, available {self.units}"
            )
        self.units     -= units
        self.updated_at = datetime.now(timezone.utc)

    def current_value(self, nav_per_unit: Decimal) -> Decimal:
        return self.units * nav_per_unit


@dataclass
class HoldingLedgerEntry:
    user_id:      UUID
    delta_units:  Decimal
    nav_per_unit: Decimal
    usdt_amount:  Decimal
    reason:       LedgerReason
    related_id:   UUID | None = None
    id:           UUID        = field(default_factory=uuid4)
    created_at:   datetime    = field(default_factory=lambda: datetime.now(timezone.utc))
