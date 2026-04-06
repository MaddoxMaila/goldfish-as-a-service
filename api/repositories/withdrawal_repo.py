from __future__ import annotations
from abc import ABC, abstractmethod
from uuid import UUID

from api.domain.withdrawal import WithdrawalRequest, WithdrawalStatus


class AbstractWithdrawalRepository(ABC):
    @abstractmethod
    async def get(self, id: UUID) -> WithdrawalRequest | None: ...

    @abstractmethod
    async def save(self, wr: WithdrawalRequest) -> WithdrawalRequest: ...

    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[WithdrawalRequest]: ...

    @abstractmethod
    async def list_by_status(
        self, status: WithdrawalStatus
    ) -> list[WithdrawalRequest]: ...


class InMemoryWithdrawalRepository(AbstractWithdrawalRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, WithdrawalRequest] = {}

    async def get(self, id: UUID) -> WithdrawalRequest | None:
        return self._store.get(id)

    async def save(self, wr: WithdrawalRequest) -> WithdrawalRequest:
        self._store[wr.id] = wr
        return wr

    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[WithdrawalRequest]:
        results = [w for w in self._store.values() if w.user_id == user_id]
        return sorted(results, key=lambda w: w.created_at, reverse=True)[offset : offset + limit]

    async def list_by_status(
        self, status: WithdrawalStatus
    ) -> list[WithdrawalRequest]:
        return [w for w in self._store.values() if w.status == status]
