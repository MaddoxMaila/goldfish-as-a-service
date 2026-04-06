"""Unit tests for DepositService."""
from decimal import Decimal
import pytest

from api.repositories.deposit_repo  import InMemoryDepositRepository
from api.repositories.holding_repo  import InMemoryHoldingRepository
from api.repositories.nav_repo      import InMemoryNAVRepository
from api.services.deposit_service   import DepositService, DepositError
from api.services.nav_service       import NAVService


@pytest.fixture
async def deps():
    nav_repo     = InMemoryNAVRepository()
    holding_repo = InMemoryHoldingRepository()
    deposit_repo = InMemoryDepositRepository()
    nav_svc      = NAVService(nav_repo)
    await nav_svc.create_genesis()
    svc = DepositService(deposit_repo, holding_repo, nav_svc)
    return svc, deposit_repo, holding_repo, nav_svc


@pytest.mark.asyncio
async def test_create_deposit(deps):
    svc, dep_repo, *_ = deps
    user_id = __import__("uuid").uuid4()
    deposit = await svc.create(user_id, Decimal("1000"))
    assert deposit.usdt_amount == Decimal("1000")
    assert deposit.status.value == "pending"


@pytest.mark.asyncio
async def test_confirm_deposit_mints_units(deps):
    svc, dep_repo, holding_repo, nav_svc = deps
    user_id = __import__("uuid").uuid4()
    deposit = await svc.create(user_id, Decimal("1000"))
    await svc.confirm(deposit.id, "TX123")

    holding = await holding_repo.get_by_user(user_id)
    assert holding is not None
    # At genesis NAV 1.0 → 1000 units
    assert holding.units == Decimal("1000")


@pytest.mark.asyncio
async def test_confirm_deposit_updates_nav(deps):
    svc, dep_repo, holding_repo, nav_svc = deps
    user_id = __import__("uuid").uuid4()
    deposit = await svc.create(user_id, Decimal("5000"))
    await svc.confirm(deposit.id, "TX456")

    nav = await nav_svc.get_current()
    assert nav.total_pool_usdt == Decimal("5000")
    assert nav.total_units == Decimal("5000")
    assert nav.nav_per_unit == Decimal("1.00000000")


@pytest.mark.asyncio
async def test_confirm_already_confirmed_raises(deps):
    svc, *_ = deps
    user_id = __import__("uuid").uuid4()
    deposit = await svc.create(user_id, Decimal("1000"))
    await svc.confirm(deposit.id, "TX001")
    with pytest.raises(DepositError):
        await svc.confirm(deposit.id, "TX002")


@pytest.mark.asyncio
async def test_reject_deposit(deps):
    svc, dep_repo, *_ = deps
    user_id = __import__("uuid").uuid4()
    deposit = await svc.create(user_id, Decimal("500"))
    rejected = await svc.reject(deposit.id)
    assert rejected.status.value == "rejected"


@pytest.mark.asyncio
async def test_negative_deposit_raises(deps):
    svc, *_ = deps
    with pytest.raises(DepositError):
        await svc.create(__import__("uuid").uuid4(), Decimal("-100"))
