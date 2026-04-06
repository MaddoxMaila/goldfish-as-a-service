"""Unit tests for NAVService — the core financial engine."""
from decimal import Decimal
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from api.domain.fund import NAVEventType
from api.domain.trade import PlatformTrade
from api.repositories.nav_repo import InMemoryNAVRepository
from api.services.nav_service import NAVError, NAVService


def make_trade(pnl: str, symbol: str = "BTC") -> PlatformTrade:
    return PlatformTrade(
        bot_trade_id=str(uuid4()),
        symbol=symbol,
        side="LONG",
        entry_price=Decimal("50000"),
        exit_price=Decimal("51000"),
        amount=Decimal("0.1"),
        leverage=5,
        margin_usdt=Decimal("1000"),
        pnl_cash_net=Decimal(pnl),
        fees_paid_usdt=Decimal("2"),
        exit_reason="TRAILING_STOP",
        opened_at=datetime.now(timezone.utc),
        closed_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def nav_repo():
    return InMemoryNAVRepository()


@pytest.fixture
async def service_with_genesis(nav_repo):
    svc = NAVService(nav_repo)
    await svc.create_genesis()
    return svc


# ── Genesis ───────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_genesis_inserts_record(nav_repo):
    svc = NAVService(nav_repo)
    rec = await svc.create_genesis()
    assert rec.event_type == NAVEventType.GENESIS
    assert rec.total_units == Decimal("0")
    assert rec.total_pool_usdt == Decimal("0")


@pytest.mark.asyncio
async def test_create_genesis_idempotent(nav_repo):
    svc = NAVService(nav_repo)
    r1 = await svc.create_genesis()
    r2 = await svc.create_genesis()
    assert r1.id == r2.id
    assert len(nav_repo._records) == 1


# ── Trade recalculation ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_winning_trade_raises_nav(service_with_genesis):
    svc = service_with_genesis
    # Simulate deposit first so there are units in circulation
    await svc.recalculate_after_deposit(Decimal("10000"), Decimal("10000"))

    trade = make_trade("+3000")
    new_nav = await svc.recalculate_after_trade(trade)

    assert new_nav.total_pool_usdt == Decimal("13000")
    assert new_nav.nav_per_unit == Decimal("1.3")  # 13000 / 10000 units
    assert new_nav.event_type == NAVEventType.TRADE
    assert new_nav.triggering_trade_id == trade.id


@pytest.mark.asyncio
async def test_losing_trade_lowers_nav(service_with_genesis):
    svc = service_with_genesis
    await svc.recalculate_after_deposit(Decimal("10000"), Decimal("10000"))

    trade = make_trade("-1000")
    new_nav = await svc.recalculate_after_trade(trade)

    assert new_nav.total_pool_usdt == Decimal("9000")
    assert new_nav.nav_per_unit == Decimal("0.9")


@pytest.mark.asyncio
async def test_nav_with_no_units_unchanged(service_with_genesis):
    """When no one has deposited, trade PnL adjusts pool but NAV stays at genesis."""
    svc   = service_with_genesis
    genesis_nav = (await svc.get_current()).nav_per_unit

    trade = make_trade("+500")
    new_nav = await svc.recalculate_after_trade(trade)

    assert new_nav.nav_per_unit == genesis_nav  # unchanged
    assert new_nav.total_pool_usdt == Decimal("500")


# ── Deposit recalculation ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_deposit_leaves_nav_unchanged(service_with_genesis):
    """Deposits increase pool AND units proportionally — NAV per unit stays same."""
    svc = service_with_genesis
    # First depositor at genesis NAV = 1.00
    r1 = await svc.recalculate_after_deposit(Decimal("10000"), Decimal("10000"))
    assert r1.nav_per_unit == Decimal("1.00")
    assert r1.total_pool_usdt == Decimal("10000")
    assert r1.total_units == Decimal("10000")

    # NAV goes up to 1.30 via a trade
    await svc.recalculate_after_trade(make_trade("+3000"))

    # Second depositor — they buy fewer units at higher price
    # 6500 USDT at NAV 1.30 = 5000 units
    r2 = await svc.recalculate_after_deposit(Decimal("6500"), Decimal("5000"))
    assert r2.nav_per_unit == Decimal("1.3")    # unchanged by deposit
    assert r2.total_pool_usdt == Decimal("19500")
    assert r2.total_units == Decimal("15000")


@pytest.mark.asyncio
async def test_late_depositor_does_not_benefit_from_past_gains():
    """Late joiner buys at higher NAV so they get fewer units — correct."""
    repo = InMemoryNAVRepository()
    svc  = NAVService(repo)
    await svc.create_genesis()

    # User A deposits 10000 at NAV 1.0 → 10000 units
    await svc.recalculate_after_deposit(Decimal("10000"), Decimal("10000"))

    # Fund earns 5000
    await svc.recalculate_after_trade(make_trade("+5000"))

    current_nav = (await svc.get_current()).nav_per_unit
    assert current_nav == Decimal("1.5")

    # User B deposits 6000 at NAV 1.5 → 4000 units
    units_b = svc.units_for_usdt(Decimal("6000"), current_nav)
    assert units_b == Decimal("4000")

    await svc.recalculate_after_deposit(Decimal("6000"), units_b)
    nav_after = await svc.get_current()

    # NAV per unit still 1.5 — User B didn't dilute User A
    assert nav_after.nav_per_unit == Decimal("1.5")


# ── Withdrawal recalculation ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_withdrawal_reduces_pool_and_units(service_with_genesis):
    svc = service_with_genesis
    await svc.recalculate_after_deposit(Decimal("10000"), Decimal("10000"))
    await svc.recalculate_after_withdrawal(Decimal("3000"), Decimal("3000"))

    current = await svc.get_current()
    assert current.total_pool_usdt == Decimal("7000")
    assert current.total_units == Decimal("7000")
    assert current.nav_per_unit == Decimal("1.00")  # unchanged


@pytest.mark.asyncio
async def test_withdrawal_excess_units_raises(service_with_genesis):
    svc = service_with_genesis
    await svc.recalculate_after_deposit(Decimal("1000"), Decimal("1000"))
    with pytest.raises(NAVError):
        await svc.recalculate_after_withdrawal(Decimal("5000"), Decimal("5000"))


# ── Utility methods ───────────────────────────────────────────────────────────

def test_units_for_usdt():
    svc = NAVService(InMemoryNAVRepository())
    assert svc.units_for_usdt(Decimal("1500"), Decimal("1.5")) == Decimal("1000")


def test_usdt_for_units():
    svc = NAVService(InMemoryNAVRepository())
    assert svc.usdt_for_units(Decimal("1000"), Decimal("1.5")) == Decimal("1500")
