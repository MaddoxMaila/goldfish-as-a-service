"""Shared pytest fixtures — in-memory repos, no DB, no network."""
import pytest

from api.repositories.user_repo import InMemoryUserRepository
from api.repositories.nav_repo import InMemoryNAVRepository
from api.repositories.holding_repo import InMemoryHoldingRepository
from api.repositories.deposit_repo import InMemoryDepositRepository
from api.repositories.withdrawal_repo import InMemoryWithdrawalRepository
from api.repositories.trade_repo import InMemoryTradeRepository
from api.repositories.fee_repo import InMemoryFeeRepository


@pytest.fixture
def user_repo():
    return InMemoryUserRepository()


@pytest.fixture
def nav_repo():
    return InMemoryNAVRepository()


@pytest.fixture
def holding_repo():
    return InMemoryHoldingRepository()


@pytest.fixture
def deposit_repo():
    return InMemoryDepositRepository()


@pytest.fixture
def withdrawal_repo():
    return InMemoryWithdrawalRepository()


@pytest.fixture
def trade_repo():
    return InMemoryTradeRepository()


@pytest.fixture
def fee_repo():
    return InMemoryFeeRepository()
