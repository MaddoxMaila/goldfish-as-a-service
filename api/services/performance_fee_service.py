from __future__ import annotations
from decimal import Decimal, ROUND_DOWN
from uuid import UUID

from api.config import settings
from api.domain.holding import HoldingLedgerEntry, LedgerReason
from api.domain.performance_fee import HighWaterMark, PerformanceFeeAccrual
from api.repositories.fee_repo import AbstractFeeRepository
from api.repositories.holding_repo import AbstractHoldingRepository

PRECISION = Decimal("0.00000001")


class PerformanceFeeService:
    def __init__(
        self,
        fee_repo:     AbstractFeeRepository,
        holding_repo: AbstractHoldingRepository,
        fee_pct:      Decimal = settings.performance_fee_pct,
    ) -> None:
        self._fees    = fee_repo
        self._holdings = holding_repo
        self._fee_pct  = fee_pct

    async def compute_accrued_fee(
        self, user_id: UUID, current_nav: Decimal
    ) -> Decimal:
        """Unrealised performance fee — what would be charged if we ran a snapshot now."""
        hwm = await self._fees.get_hwm(user_id)
        if not hwm or current_nav <= hwm.hwm_nav_per_unit:
            return Decimal("0")

        holding = await self._holdings.get_by_user(user_id)
        if not holding or holding.units == 0:
            return Decimal("0")

        gain_per_unit = current_nav - hwm.hwm_nav_per_unit
        gross_gain    = gain_per_unit * holding.units
        return (gross_gain * self._fee_pct).quantize(PRECISION, rounding=ROUND_DOWN)

    async def charge_all(self, current_nav: Decimal) -> list[PerformanceFeeAccrual]:
        """
        Charge performance fees for all users above their HWM.
        Called monthly or on-demand by admin.
        Fee is deducted by burning units worth the fee USDT amount.
        """
        holdings = await self._holdings.list_all_holdings()
        accruals = []

        for holding in holdings:
            accrual = await self._charge_user(holding.user_id, current_nav)
            if accrual:
                accruals.append(accrual)

        return accruals

    async def _charge_user(
        self, user_id: UUID, current_nav: Decimal
    ) -> PerformanceFeeAccrual | None:
        hwm = await self._fees.get_hwm(user_id)
        if hwm is None:
            # First time — set HWM at current NAV, nothing to charge yet
            new_hwm = HighWaterMark(user_id=user_id, hwm_nav_per_unit=current_nav)
            await self._fees.save_hwm(new_hwm)
            return None

        if current_nav <= hwm.hwm_nav_per_unit:
            return None  # Not above HWM — no fee

        holding = await self._holdings.get_by_user(user_id)
        if not holding or holding.units == 0:
            return None

        fee_usdt   = await self.compute_accrued_fee(user_id, current_nav)
        units_to_burn = (fee_usdt / current_nav).quantize(PRECISION, rounding=ROUND_DOWN)

        if units_to_burn <= 0:
            return None

        # Burn units from user's holding
        holding.burn(units_to_burn)
        await self._holdings.save(holding)

        # Ledger entry
        entry = HoldingLedgerEntry(
            user_id=user_id,
            delta_units=-units_to_burn,
            nav_per_unit=current_nav,
            usdt_amount=fee_usdt,
            reason=LedgerReason.FEE_DEDUCTION,
        )
        await self._holdings.append_ledger(entry)

        # Record accrual
        accrual = PerformanceFeeAccrual(
            user_id=user_id,
            units_charged=units_to_burn,
            nav_per_unit=current_nav,
            usdt_value=fee_usdt,
            period_start_nav=hwm.hwm_nav_per_unit,
            period_end_nav=current_nav,
        )
        await self._fees.save_accrual(accrual)

        # Update HWM to current NAV
        hwm.update(current_nav)
        await self._fees.save_hwm(hwm)

        return accrual
