"""
WebSocket connection manager + Redis pub/sub bridge.

Architecture:
  Bot closes trade
    → POST /webhook/trade-closed
      → Celery: recalculate_nav_after_trade
        → Redis PUBLISH "nav:updates" {nav_per_unit, total_pool_usdt, ...}
          → WebSocket subscriber picks it up
            → broadcasts to all connected clients

This keeps the WebSocket layer completely decoupled from the NAV engine.
"""
from __future__ import annotations
import asyncio
import json
import logging
from typing import Any

import redis.asyncio as aioredis
from fastapi import WebSocket

from api.config import settings
from api.infrastructure.redis_client import NAV_CHANNEL

log = logging.getLogger("ws_manager")


class ConnectionManager:
    """Tracks all active WebSocket connections and broadcasts messages."""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.append(ws)
        log.info(f"WS connected — total: {len(self._connections)}")

    def disconnect(self, ws: WebSocket) -> None:
        self._connections = [c for c in self._connections if c is not ws]
        log.info(f"WS disconnected — total: {len(self._connections)}")

    async def broadcast(self, message: dict[str, Any]) -> None:
        dead = []
        for ws in self._connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


# Singleton used by the router and the background subscriber task
manager = ConnectionManager()


async def redis_nav_subscriber() -> None:
    """
    Long-running background task: subscribes to Redis pub/sub and
    broadcasts every NAV update to all connected WebSocket clients.
    Started in FastAPI lifespan.
    """
    r = aioredis.from_url(settings.redis_url, decode_responses=True)
    pubsub = r.pubsub()
    await pubsub.subscribe(NAV_CHANNEL)
    log.info(f"Subscribed to Redis channel: {NAV_CHANNEL}")

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            try:
                data = json.loads(message["data"])
                await manager.broadcast({"type": "nav_update", "data": data})
            except Exception as exc:
                log.warning(f"Failed to broadcast NAV update: {exc}")
    except asyncio.CancelledError:
        pass
    finally:
        await pubsub.unsubscribe(NAV_CHANNEL)
        await r.aclose()
        log.info("Redis NAV subscriber stopped")
