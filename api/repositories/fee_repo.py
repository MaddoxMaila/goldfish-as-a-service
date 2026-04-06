from __future__ import annotations
from abc import ABC, abstractmethod
from uuid import UUID

from api.domain.performance_fee import HighWaterMark, PerformanceFeeAccrual


class AbstractFeeRepository(ABC):
    @abstractmethod
    async def get_hwm(self, user_id: UUID) -> HighWaterMark | None: ...

    @abstractmethod
    async def save_hwm(self, hwm: HighWaterMark) -> HighWaterMark: ...

    @abstractmethod
    async def save_accrual(
        self, accrual: PerformanceFeeAccrual
    ) -> PerformanceFeeAccrual: ...

    @abstractmethod
    async def list_accruals(
        self, user_id: UUID | None = None
    ) -> list[PerformanceFeeAccrual]: ...


class InMemoryFeeRepository(AbstractFeeRepository):
    def __init__(self) -> None:
        self._hwm: dict[UUID, HighWaterMark] = {}
        self._accruals: list[PerformanceFeeAccrual] = []

    async def get_hwm(self, user_id: UUID) -> HighWaterMark | None:
        return self._hwm.get(user_id)

    async def save_hwm(self, hwm: HighWaterMark) -> HighWaterMark:
        self._hwm[hwm.user_id] = hwm
        return hwm

    async def save_accrual(
        self, accrual: PerformanceFeeAccrual
    ) -> PerformanceFeeAccrual:
        self._accruals.append(accrual)
        return accrual

    async def list_accruals(
        self, user_id: UUID | None = None
    ) -> list[PerformanceFeeAccrual]:
        if user_id:
            return [a for a in self._accruals if a.user_id == user_id]
        return list(self._accruals)
