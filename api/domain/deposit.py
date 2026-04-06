from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


class DepositStatus(str, Enum):
    PENDING   = "pending"
    CONFIRMED = "confirmed"
    REJECTED  = "rejected"


@dataclass
class Deposit:
    user_id:     UUID
    usdt_amount: Decimal
    status:      DepositStatus = DepositStatus.PENDING
    tx_reference:        str | None     = None
    units_issued:        Decimal | None = None
    nav_per_unit_at_issue: Decimal | None = None
    confirmed_at:        datetime | None  = None
    id:          UUID     = field(default_factory=uuid4)
    created_at:  datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def confirm(self, units_issued: Decimal, nav_per_unit: Decimal, tx_reference: str) -> None:
        if self.status != DepositStatus.PENDING:
            raise ValueError(f"Cannot confirm deposit in status '{self.status}'")
        self.status               = DepositStatus.CONFIRMED
        self.units_issued         = units_issued
        self.nav_per_unit_at_issue = nav_per_unit
        self.tx_reference         = tx_reference
        self.confirmed_at         = datetime.now(timezone.utc)

    def reject(self) -> None:
        if self.status != DepositStatus.PENDING:
            raise ValueError(f"Cannot reject deposit in status '{self.status}'")
        self.status = DepositStatus.REJECTED

    @property
    def is_pending(self) -> bool:
        return self.status == DepositStatus.PENDING
