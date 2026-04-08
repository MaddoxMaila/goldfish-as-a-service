"""WebSocket endpoints — real-time NAV and log feeds."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.infrastructure.websocket_manager import manager, log_manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/nav")
async def nav_feed(ws: WebSocket) -> None:
    """
    Connect to receive real-time NAV updates.

    Message format: {"type": "nav_update", "data": {...}}
    """
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)


@router.websocket("/ws/logs")
async def log_feed(ws: WebSocket) -> None:
    """
    Connect to receive real-time bot log lines.

    Message format: {"type": "log_line", "data": {"ts": "...", "level": "INFO", "logger": "bot.futures", "message": "..."}}
    """
    await log_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        log_manager.disconnect(ws)
