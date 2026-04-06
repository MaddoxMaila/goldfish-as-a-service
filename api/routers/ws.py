"""WebSocket endpoint — real-time NAV feed."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.infrastructure.websocket_manager import manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/nav")
async def nav_feed(ws: WebSocket) -> None:
    """
    Connect to receive real-time NAV updates.

    Message format:
    {
        "type": "nav_update",
        "data": {
            "nav_per_unit":    "1.23456789",
            "total_pool_usdt": "150000.00000000",
            "total_units":     "120000.00000000",
            "timestamp":       "2026-04-06T10:23:45+00:00"
        }
    }
    """
    await manager.connect(ws)
    try:
        while True:
            # Keep connection alive; clients send pings
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
