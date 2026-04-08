from __future__ import annotations
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from api.config import settings
from api.infrastructure.rate_limit import limiter
from api.infrastructure.websocket_manager import redis_nav_subscriber, redis_log_subscriber
from api.routers import admin, auth, deposits, nav, portfolio, public, trades, webhook, withdrawals, ws

log = logging.getLogger("platform")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Seed genesis NAV record if the fund has never been initialised
    try:
        from api.infrastructure.database import AsyncSessionFactory
        from api.repositories.sql_repos import SQLNAVRepository
        from api.services.nav_service import NAVService
        async with AsyncSessionFactory() as session:
            nav_svc = NAVService(SQLNAVRepository(session))
            await nav_svc.create_genesis()
            log.info("NAV genesis check: OK")
    except Exception as exc:
        log.warning(f"NAV genesis seed failed (will retry on next start): {exc}")

    nav_task = asyncio.create_task(redis_nav_subscriber())
    log_task = asyncio.create_task(redis_log_subscriber())
    log.info("Platform API started")
    yield
    nav_task.cancel()
    log_task.cancel()
    for task in (nav_task, log_task):
        try:
            await task
        except asyncio.CancelledError:
            pass
    log.info("Platform API stopped")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Bot as a Service",
        version="1.0.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    # ── Rate limiter ──────────────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ── CORS ──────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    prefix = "/api/v1"
    app.include_router(auth.router,        prefix=prefix)
    app.include_router(webhook.router,    prefix=prefix)
    app.include_router(public.router,     prefix=prefix)
    app.include_router(nav.router,        prefix=prefix)
    app.include_router(trades.router,     prefix=prefix)
    app.include_router(portfolio.router,  prefix=prefix)
    app.include_router(deposits.router,   prefix=prefix)
    app.include_router(withdrawals.router, prefix=prefix)
    app.include_router(admin.router,      prefix=prefix)
    app.include_router(ws.router)         # WebSocket — no /api/v1 prefix

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
