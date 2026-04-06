from __future__ import annotations
from decimal import Decimal
from uuid import UUID

from api.domain.deposit import Deposit, DepositStatus
from api.domain.holding import HoldingLedgerEntry, LedgerReason
from api.repositories.deposit_repo import AbstractDepositRepository
from api.repositories.holding_repo import AbstractHoldingRepository
from api.services.nav_service import NAVService


class DepositError(Exception):
    pass


class DepositService:
    def __init__(
        self,
        deposit_repo: AbstractDepositRepository,
        holding_repo: AbstractHoldingRepository,
        nav_service:  NAVService,
    ) -> None:
        self._deposits = deposit_repo
        self._holdings = holding_repo
        self._nav      = nav_service

    async def create(self, user_id: UUID, usdt_amount: Decimal) -> Deposit:
        if usdt_amount <= 0:
            raise DepositError("Deposit amount must be positive")
        deposit = Deposit(user_id=user_id, usdt_amount=usdt_amount)
        return await self._deposits.save(deposit)

    async def confirm(
        self, deposit_id: UUID, tx_reference: str
    ) -> Deposit:
        deposit = await self._deposits.get(deposit_id)
        if not deposit:
            raise DepositError(f"Deposit {deposit_id} not found")
        if not deposit.is_pending:
            raise DepositError(f"Deposit is already {deposit.status}")

        current_nav  = await self._nav.get_current()
        nav_per_unit = current_nav.nav_per_unit
        units        = self._nav.units_for_usdt(deposit.usdt_amount, nav_per_unit)

        # Mutate domain object and persist atomically
        deposit.confirm(units, nav_per_unit, tx_reference)
        await self._deposits.save(deposit)

        # Mint units into user's holding
        holding = await self._holdings.get_by_user(deposit.user_id)
        if holding is None:
            from api.domain.holding import Holding
            holding = Holding(user_id=deposit.user_id)
        holding.mint(units)
        await self._holdings.save(holding)

        # Append ledger entry (immutable audit trail)
        entry = HoldingLedgerEntry(
            user_id=deposit.user_id,
            delta_units=units,
            nav_per_unit=nav_per_unit,
            usdt_amount=deposit.usdt_amount,
            reason=LedgerReason.DEPOSIT,
            related_id=deposit.id,
        )
        await self._holdings.append_ledger(entry)

        # Update NAV record to reflect larger pool
        await self._nav.recalculate_after_deposit(deposit.usdt_amount, units)

        return deposit

    async def reject(self, deposit_id: UUID) -> Deposit:
        deposit = await self._deposits.get(deposit_id)
        if not deposit:
            raise DepositError(f"Deposit {deposit_id} not found")
        deposit.reject()
        return await self._deposits.save(deposit)

    async def list_for_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[Deposit]:
        return await self._deposits.list_by_user(user_id, offset, limit)

    async def list_pending(self) -> list[Deposit]:
        return await self._deposits.list_by_status(DepositStatus.PENDING)
