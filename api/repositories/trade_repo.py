from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from api.domain.trade import PlatformTrade


class AbstractTradeRepository(ABC):
    @abstractmethod
    async def get(self, id: UUID) -> PlatformTrade | None: ...

    @abstractmethod
    async def get_by_bot_trade_id(self, bot_trade_id: str) -> PlatformTrade | None: ...

    @abstractmethod
    async def save(self, trade: PlatformTrade) -> PlatformTrade: ...

    @abstractmethod
    async def list_history(
        self,
        from_dt: datetime | None = None,
        to_dt: datetime | None = None,
        symbol: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[PlatformTrade]: ...


class InMemoryTradeRepository(AbstractTradeRepository):
    def __init__(self) -> None:
        self._store: dict[UUID, PlatformTrade] = {}

    async def get(self, id: UUID) -> PlatformTrade | None:
        return self._store.get(id)

    async def get_by_bot_trade_id(self, bot_trade_id: str) -> PlatformTrade | None:
        return next(
            (t for t in self._store.values() if t.bot_trade_id == bot_trade_id), None
        )

    async def save(self, trade: PlatformTrade) -> PlatformTrade:
        self._store[trade.id] = trade
        return trade

    async def list_history(
        self,
        from_dt: datetime | None = None,
        to_dt: datetime | None = None,
        symbol: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[PlatformTrade]:
        results = list(self._store.values())
        if from_dt:
            results = [t for t in results if t.closed_at >= from_dt]
        if to_dt:
            results = [t for t in results if t.closed_at <= to_dt]
        if symbol:
            results = [t for t in results if t.symbol == symbol]
        results.sort(key=lambda t: t.closed_at, reverse=True)
        return results[offset : offset + limit]
