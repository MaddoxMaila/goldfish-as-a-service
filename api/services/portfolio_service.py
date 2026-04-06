from __future__ import annotations
from decimal import Decimal
from uuid import UUID

from api.repositories.deposit_repo import AbstractDepositRepository
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository
from api.services.nav_service import NAVService
from api.services.performance_fee_service import PerformanceFeeService


class PortfolioService:
    def __init__(
        self,
        holding_repo:    AbstractHoldingRepository,
        deposit_repo:    AbstractDepositRepository,
        withdrawal_repo: AbstractWithdrawalRepository,
        nav_service:     NAVService,
        fee_service:     PerformanceFeeService,
    ) -> None:
        self._holdings    = holding_repo
        self._deposits    = deposit_repo
        self._withdrawals = withdrawal_repo
        self._nav         = nav_service
        self._fees        = fee_service

    async def get_summary(self, user_id: UUID) -> dict:
        current_nav = await self._nav.get_current()
        holding     = await self._holdings.get_by_user(user_id)
        units       = holding.units if holding else Decimal("0")

        current_value   = self._nav.usdt_for_units(units, current_nav.nav_per_unit)
        total_deposited = await self._total_deposited(user_id)
        total_withdrawn = await self._total_withdrawn(user_id)
        net_invested    = total_deposited - total_withdrawn
        net_pnl         = current_value - net_invested
        net_pnl_pct     = (
            (net_pnl / net_invested * 100) if net_invested > 0 else Decimal("0")
        )
        accrued_fee     = await self._fees.compute_accrued_fee(user_id, current_nav.nav_per_unit)

        return {
            "units":             str(units),
            "nav_per_unit":      str(current_nav.nav_per_unit),
            "current_value_usdt": str(current_value),
            "total_deposited_usdt": str(total_deposited),
            "total_withdrawn_usdt": str(total_withdrawn),
            "net_invested_usdt":    str(net_invested),
            "net_pnl_usdt":         str(net_pnl),
            "net_pnl_pct":          str(net_pnl_pct.quantize(Decimal("0.01"))),
            "accrued_performance_fee_usdt": str(accrued_fee),
        }

    async def get_ledger(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[dict]:
        entries = await self._holdings.list_ledger(user_id, offset, limit)
        return [
            {
                "id":           str(e.id),
                "delta_units":  str(e.delta_units),
                "nav_per_unit": str(e.nav_per_unit),
                "usdt_amount":  str(e.usdt_amount),
                "reason":       e.reason.value,
                "created_at":   e.created_at.isoformat(),
            }
            for e in entries
        ]

    async def _total_deposited(self, user_id: UUID) -> Decimal:
        from api.domain.deposit import DepositStatus
        deposits = await self._deposits.list_by_user(user_id, limit=10000)
        return sum(
            (d.usdt_amount for d in deposits if d.status == DepositStatus.CONFIRMED),
            Decimal("0"),
        )

    async def _total_withdrawn(self, user_id: UUID) -> Decimal:
        from api.domain.withdrawal import WithdrawalStatus
        wrs = await self._withdrawals.list_by_user(user_id, limit=10000)
        return sum(
            (w.usdt_paid for w in wrs if w.status == WithdrawalStatus.COMPLETED and w.usdt_paid),
            Decimal("0"),
        )
