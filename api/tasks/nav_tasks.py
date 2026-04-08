"""
Celery tasks for NAV recalculation.

These run in a separate worker process so the webhook endpoint returns
202 Accepted immediately without blocking the bot.
"""
import asyncio
from uuid import UUID

from api.tasks.celery_app import celery_app


@celery_app.task(
    name="nav.recalculate_after_trade",
    bind=True,
    max_retries=5,
    default_retry_delay=10,
)
def recalculate_nav_after_trade(self, trade_id: str) -> dict:
    """
    Fetch the persisted PlatformTrade, recalculate NAV, then publish
    the new NAV to Redis so WebSocket clients receive it instantly.
    """
    try:
        return asyncio.get_event_loop().run_until_complete(
            _async_recalculate(UUID(trade_id))
        )
    except Exception as exc:
        raise self.retry(exc=exc)


async def _async_recalculate(trade_id: UUID) -> dict:
    from api.infrastructure.database import AsyncSessionFactory
    from api.infrastructure.redis_client import publish_nav_update
    from api.repositories.sql_repos import SQLTradeRepository, SQLNAVRepository
    from api.services.nav_service import NAVService

    async with AsyncSessionFactory() as session:
        trade_repo = SQLTradeRepository(session)
        nav_repo   = SQLNAVRepository(session)
        nav_svc    = NAVService(nav_repo)

        # Ensure genesis exists so recalculate_after_trade never raises NAVError
        await nav_svc.create_genesis()

        trade = await trade_repo.get(trade_id)
        if not trade:
            raise ValueError(f"Trade {trade_id} not found")

        new_nav = await nav_svc.recalculate_after_trade(trade)
        await session.commit()

    # Publish to Redis pub/sub for WebSocket broadcast
    await publish_nav_update(
        nav_per_unit=str(new_nav.nav_per_unit),
        total_pool_usdt=str(new_nav.total_pool_usdt),
        total_units=str(new_nav.total_units),
    )

    return {
        "nav_per_unit":    str(new_nav.nav_per_unit),
        "total_pool_usdt": str(new_nav.total_pool_usdt),
        "total_units":     str(new_nav.total_units),
    }
