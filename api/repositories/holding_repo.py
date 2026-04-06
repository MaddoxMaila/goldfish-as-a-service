from __future__ import annotations
from abc import ABC, abstractmethod
from uuid import UUID

from api.domain.holding import Holding, HoldingLedgerEntry


class AbstractHoldingRepository(ABC):
    @abstractmethod
    async def get_by_user(self, user_id: UUID) -> Holding | None: ...

    @abstractmethod
    async def save(self, holding: Holding) -> Holding: ...

    @abstractmethod
    async def append_ledger(self, entry: HoldingLedgerEntry) -> HoldingLedgerEntry: ...

    @abstractmethod
    async def list_ledger(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[HoldingLedgerEntry]: ...

    @abstractmethod
    async def list_all_holdings(self) -> list[Holding]: ...


class InMemoryHoldingRepository(AbstractHoldingRepository):
    def __init__(self) -> None:
        self._holdings: dict[UUID, Holding] = {}
        self._ledger: list[HoldingLedgerEntry] = []

    async def get_by_user(self, user_id: UUID) -> Holding | None:
        return self._holdings.get(user_id)

    async def save(self, holding: Holding) -> Holding:
        self._holdings[holding.user_id] = holding
        return holding

    async def append_ledger(self, entry: HoldingLedgerEntry) -> HoldingLedgerEntry:
        self._ledger.append(entry)
        return entry

    async def list_ledger(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[HoldingLedgerEntry]:
        user_entries = [e for e in self._ledger if e.user_id == user_id]
        return user_entries[offset : offset + limit]

    async def list_all_holdings(self) -> list[Holding]:
        return list(self._holdings.values())
