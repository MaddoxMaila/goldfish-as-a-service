from __future__ import annotations
from abc import ABC, abstractmethod
from uuid import UUID

from api.domain.deposit import Deposit, DepositStatus


class AbstractDepositRepository(ABC):
    @abstractmethod
    async def get(self, id: UUID) -> Deposit | None: ...

    @abstractmethod
    async def save(self, deposit: Deposit) -> Deposit: ...

    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[Deposit]: ...

    @abstractmethod
    async def list_by_status(self, status: DepositStatus) -> list[Deposit]: ...


class InMemoryDepositRepository(AbstractDepositRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, Deposit] = {}

    async def get(self, id: UUID) -> Deposit | None:
        return self._store.get(id)

    async def save(self, deposit: Deposit) -> Deposit:
        self._store[deposit.id] = deposit
        return deposit

    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[Deposit]:
        results = [d for d in self._store.values() if d.user_id == user_id]
        return sorted(results, key=lambda d: d.created_at, reverse=True)[offset : offset + limit]

    async def list_by_status(self, status: DepositStatus) -> list[Deposit]:
        return [d for d in self._store.values() if d.status == status]
