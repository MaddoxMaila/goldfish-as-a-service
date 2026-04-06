from __future__ import annotations
import json
from datetime import datetime, timezone

import redis.asyncio as aioredis

from api.config import settings

_pool: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _pool
    if _pool is None:
        _pool = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _pool


# ── Token blacklist (refresh token revocation) ────────────────────────────────

async def blacklist_token(jti: str, expires_at: datetime) -> None:
    r = get_redis()
    ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    if ttl > 0:
        await r.setex(f"bl:{jti}", ttl, "1")


async def is_token_blacklisted(jti: str) -> bool:
    r = get_redis()
    return bool(await r.exists(f"bl:{jti}"))


# ── NAV pub/sub (WebSocket broadcast) ─────────────────────────────────────────

NAV_CHANNEL = "nav:updates"


async def publish_nav_update(nav_per_unit: str, total_pool_usdt: str, total_units: str) -> None:
    r = get_redis()
    payload = json.dumps({
        "nav_per_unit":    nav_per_unit,
        "total_pool_usdt": total_pool_usdt,
        "total_units":     total_units,
        "timestamp":       datetime.now(timezone.utc).isoformat(),
    })
    await r.publish(NAV_CHANNEL, payload)
