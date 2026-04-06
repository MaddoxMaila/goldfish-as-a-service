from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4


class WithdrawalStatus(str, Enum):
    PENDING    = "pending"
    APPROVED   = "approved"
    PROCESSING = "processing"
    COMPLETED  = "completed"
    REJECTED   = "rejected"


@dataclass
class WithdrawalRequest:
    user_id:                UUID
    units_requested:        Decimal
    usdt_estimate:          Decimal
    nav_per_unit_at_request: Decimal
    status:                 WithdrawalStatus = WithdrawalStatus.PENDING
    usdt_paid:              Decimal | None   = None
    nav_per_unit_at_completion: Decimal | None = None
    admin_notes:            str | None       = None
    processed_at:           datetime | None  = None
    id:                     UUID     = field(default_factory=uuid4)
    created_at:             datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def approve(self, notes: str | None = None) -> None:
        if self.status != WithdrawalStatus.PENDING:
            raise ValueError(f"Cannot approve withdrawal in status '{self.status}'")
        self.status      = WithdrawalStatus.APPROVED
        self.admin_notes = notes

    def complete(self, usdt_paid: Decimal, nav_per_unit: Decimal) -> None:
        if self.status not in (WithdrawalStatus.APPROVED, WithdrawalStatus.PROCESSING):
            raise ValueError(f"Cannot complete withdrawal in status '{self.status}'")
        self.status                    = WithdrawalStatus.COMPLETED
        self.usdt_paid                 = usdt_paid
        self.nav_per_unit_at_completion = nav_per_unit
        self.processed_at              = datetime.now(timezone.utc)

    def reject(self, notes: str | None = None) -> None:
        if self.status not in (WithdrawalStatus.PENDING, WithdrawalStatus.APPROVED):
            raise ValueError(f"Cannot reject withdrawal in status '{self.status}'")
        self.status      = WithdrawalStatus.REJECTED
        self.admin_notes = notes
        self.processed_at = datetime.now(timezone.utc)

    @property
    def is_pending(self) -> bool:
        return self.status == WithdrawalStatus.PENDING
