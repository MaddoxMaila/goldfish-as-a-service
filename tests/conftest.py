"""Shared pytest fixtures — in-memory repos, no DB, no network."""
import pytest


@pytest.fixture
def anyio_backend():
    return "asyncio"
