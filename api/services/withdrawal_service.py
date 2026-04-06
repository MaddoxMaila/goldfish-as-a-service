from __future__ import annotations
from decimal import Decimal
from uuid import UUID

from api.domain.holding import HoldingLedgerEntry, LedgerReason
from api.domain.withdrawal import WithdrawalRequest, WithdrawalStatus
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository
from api.services.nav_service import NAVService


class WithdrawalError(Exception):
    pass


class WithdrawalService:
    def __init__(
        self,
        withdrawal_repo: AbstractWithdrawalRepository,
        holding_repo:    AbstractHoldingRepository,
        nav_service:     NAVService,
    ) -> None:
        self._withdrawals = withdrawal_repo
        self._holdings    = holding_repo
        self._nav         = nav_service

    async def create(self, user_id: UUID, units_requested: Decimal) -> WithdrawalRequest:
        if units_requested <= 0:
            raise WithdrawalError("Units requested must be positive")

        holding = await self._holdings.get_by_user(user_id)
        if not holding or holding.units < units_requested:
            raise WithdrawalError(
                f"Insufficient units: requested {units_requested}, "
                f"available {holding.units if holding else 0}"
            )

        current_nav  = await self._nav.get_current()
        usdt_estimate = self._nav.usdt_for_units(units_requested, current_nav.nav_per_unit)

        wr = WithdrawalRequest(
            user_id=user_id,
            units_requested=units_requested,
            usdt_estimate=usdt_estimate,
            nav_per_unit_at_request=current_nav.nav_per_unit,
        )
        return await self._withdrawals.save(wr)

    async def approve(
        self, withdrawal_id: UUID, notes: str | None = None
    ) -> WithdrawalRequest:
        wr = await self._get_or_raise(withdrawal_id)
        wr.approve(notes)
        return await self._withdrawals.save(wr)

    async def complete(
        self, withdrawal_id: UUID, usdt_paid: Decimal
    ) -> WithdrawalRequest:
        wr = await self._get_or_raise(withdrawal_id)

        current_nav = await self._nav.get_current()
        wr.complete(usdt_paid, current_nav.nav_per_unit)
        await self._withdrawals.save(wr)

        # Burn units from holding
        holding = await self._holdings.get_by_user(wr.user_id)
        if not holding:
            raise WithdrawalError("Holding not found for user")
        holding.burn(wr.units_requested)
        await self._holdings.save(holding)

        # Ledger entry
        entry = HoldingLedgerEntry(
            user_id=wr.user_id,
            delta_units=-wr.units_requested,
            nav_per_unit=current_nav.nav_per_unit,
            usdt_amount=usdt_paid,
            reason=LedgerReason.WITHDRAWAL,
            related_id=wr.id,
        )
        await self._holdings.append_ledger(entry)

        # Update pool NAV
        await self._nav.recalculate_after_withdrawal(usdt_paid, wr.units_requested)

        return wr

    async def reject(
        self, withdrawal_id: UUID, notes: str | None = None
    ) -> WithdrawalRequest:
        wr = await self._get_or_raise(withdrawal_id)
        wr.reject(notes)
        return await self._withdrawals.save(wr)

    async def list_for_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[WithdrawalRequest]:
        return await self._withdrawals.list_by_user(user_id, offset, limit)

    async def list_pending(self) -> list[WithdrawalRequest]:
        return await self._withdrawals.list_by_status(WithdrawalStatus.PENDING)

    async def _get_or_raise(self, withdrawal_id: UUID) -> WithdrawalRequest:
        wr = await self._withdrawals.get(withdrawal_id)
        if not wr:
            raise WithdrawalError(f"Withdrawal {withdrawal_id} not found")
        return wr
