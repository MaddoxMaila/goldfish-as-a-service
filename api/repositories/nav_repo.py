from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from api.domain.fund import NAVRecord


class AbstractNAVRepository(ABC):
    @abstractmethod
    async def get_latest(self) -> NAVRecord | None: ...

    @abstractmethod
    async def insert(self, record: NAVRecord) -> NAVRecord: ...

    @abstractmethod
    async def list_history(
        self, from_dt: datetime, to_dt: datetime
    ) -> list[NAVRecord]: ...


class InMemoryNAVRepository(AbstractNAVRepository):
    def __init__(self) -> None:
        self._records: list[NAVRecord] = []

    async def get_latest(self) -> NAVRecord | None:
        return self._records[-1] if self._records else None

    async def insert(self, record: NAVRecord) -> NAVRecord:
        self._records.append(record)
        return record

    async def list_history(
        self, from_dt: datetime, to_dt: datetime
    ) -> list[NAVRecord]:
        return [r for r in self._records if from_dt <= r.created_at <= to_dt]
