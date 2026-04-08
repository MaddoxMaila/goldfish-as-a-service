from __future__ import annotations
from decimal import Decimal, ROUND_DOWN
from uuid import UUID

from api.domain.fund import NAVEventType, NAVRecord
from api.domain.trade import PlatformTrade
from api.repositories.nav_repo import AbstractNAVRepository

PRECISION = Decimal("0.00000001")  # 8 decimal places
DEFAULT_GENESIS_NAV = Decimal("1.00")


class NAVError(Exception):
    pass


class NAVService:
    """
    Core NAV engine.

    Algorithm:
        new_pool  = old_pool + trade.pnl_cash_net
        new_nav   = new_pool / total_units          (units never change on a trade)

    Thread/concurrency safety: the repository implementation must use
    SELECT FOR UPDATE (or equivalent) when fetching the latest record
    before inserting the next one.
    """

    def __init__(
        self,
        nav_repo: AbstractNAVRepository,
        genesis_nav_per_unit: Decimal = DEFAULT_GENESIS_NAV,
    ) -> None:
        self._nav = nav_repo
        self._genesis_nav = genesis_nav_per_unit

    async def get_current(self) -> NAVRecord:
        record = await self._nav.get_latest()
        if record is None:
            raise NAVError("NAV not initialised — run create_genesis() first")
        return record

    async def create_genesis(self) -> NAVRecord:
        """Called once when the platform starts and the fund has no investors yet."""
        existing = await self._nav.get_latest()
        if existing is not None:
            return existing  # idempotent
        record = NAVRecord(
            nav_per_unit=self._genesis_nav,
            total_pool_usdt=Decimal("0"),
            total_units=Decimal("0"),
            event_type=NAVEventType.GENESIS,
        )
        return await self._nav.insert(record)

    async def recalculate_after_trade(self, trade: PlatformTrade) -> NAVRecord:
        current = await self.get_current()

        if current.total_units == 0:
            # No investors yet — trade PnL just adjusts the pool but NAV stays at genesis
            new_pool = current.total_pool_usdt + trade.pnl_cash_net
            new_nav  = current.nav_per_unit
        else:
            new_pool = current.total_pool_usdt + trade.pnl_cash_net
            new_nav  = (new_pool / current.total_units).quantize(PRECISION, rounding=ROUND_DOWN)

        record = NAVRecord(
            nav_per_unit=new_nav,
            total_pool_usdt=new_pool.quantize(PRECISION, rounding=ROUND_DOWN),
            total_units=current.total_units,
            event_type=NAVEventType.TRADE,
            triggering_trade_id=trade.id,
        )
        return await self._nav.insert(record)

    async def recalculate_after_deposit(
        self, usdt_amount: Decimal, units_issued: Decimal
    ) -> NAVRecord:
        """
        Deposit mints new units at the current NAV.
        Pool value increases, total units increase, NAV per unit stays the same.
        """
        current  = await self.get_current()
        new_pool  = current.total_pool_usdt + usdt_amount
        new_units = current.total_units + units_issued
        # NAV per unit is unchanged by a deposit
        record = NAVRecord(
            nav_per_unit=current.nav_per_unit,
            total_pool_usdt=new_pool.quantize(PRECISION, rounding=ROUND_DOWN),
            total_units=new_units.quantize(PRECISION, rounding=ROUND_DOWN),
            event_type=NAVEventType.DEPOSIT,
        )
        return await self._nav.insert(record)

    async def recalculate_after_withdrawal(
        self, usdt_amount: Decimal, units_burned: Decimal
    ) -> NAVRecord:
        """
        Withdrawal burns units.
        Pool value decreases, total units decrease, NAV per unit stays the same.
        """
        current   = await self.get_current()
        new_pool  = current.total_pool_usdt - usdt_amount
        new_units = current.total_units - units_burned
        if new_units < 0:
            raise NAVError("Cannot burn more units than exist in the pool")
        record = NAVRecord(
            nav_per_unit=current.nav_per_unit,
            total_pool_usdt=new_pool.quantize(PRECISION, rounding=ROUND_DOWN),
            total_units=new_units.quantize(PRECISION, rounding=ROUND_DOWN),
            event_type=NAVEventType.WITHDRAWAL,
        )
        return await self._nav.insert(record)

    def units_for_usdt(self, usdt_amount: Decimal, nav_per_unit: Decimal) -> Decimal:
        """How many units does usdt_amount buy at the given NAV?"""
        if nav_per_unit <= 0:
            raise NAVError("NAV per unit must be positive")
        return (usdt_amount / nav_per_unit).quantize(PRECISION, rounding=ROUND_DOWN)

    def usdt_for_units(self, units: Decimal, nav_per_unit: Decimal) -> Decimal:
        """What is the USDT value of a given number of units?"""
        return (units * nav_per_unit).quantize(PRECISION, rounding=ROUND_DOWN)
