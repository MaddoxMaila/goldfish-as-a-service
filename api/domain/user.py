from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4


class UserRole(str, Enum):
    USER  = "user"
    ADMIN = "admin"


class UserStatus(str, Enum):
    ACTIVE      = "active"
    SUSPENDED   = "suspended"
    PENDING_KYC = "pending_kyc"


@dataclass
class User:
    email:      str
    hashed_pw:  str
    role:       UserRole   = UserRole.USER
    status:     UserStatus = UserStatus.ACTIVE
    id:         UUID       = field(default_factory=uuid4)
    created_at: datetime   = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime   = field(default_factory=lambda: datetime.now(timezone.utc))

    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE

    def suspend(self) -> None:
        self.status     = UserStatus.SUSPENDED
        self.updated_at = datetime.now(timezone.utc)

    def activate(self) -> None:
        self.status     = UserStatus.ACTIVE
        self.updated_at = datetime.now(timezone.utc)
