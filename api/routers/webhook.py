from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.dependencies import get_user_repo
from api.repositories.trade_repo import AbstractTradeRepository, InMemoryTradeRepository
from api.services.trade_ingestion_service import (
    DuplicateTradeError,
    TradeIngestionService,
    WebhookAuthError,
)
from api.tasks.nav_tasks import recalculate_nav_after_trade

router = APIRouter(prefix="/webhook", tags=["webhook"])


def get_trade_repo() -> AbstractTradeRepository:
    raise NotImplementedError("Inject a real TradeRepository")


def get_ingestion_service(
    trade_repo: Annotated[AbstractTradeRepository, Depends(get_trade_repo)],
) -> TradeIngestionService:
    return TradeIngestionService(trade_repo)


@router.post("/trade-closed", status_code=status.HTTP_202_ACCEPTED)
async def trade_closed(
    request: Request,
    ingestion_svc: Annotated[TradeIngestionService, Depends(get_ingestion_service)],
) -> dict:
    body = await request.body()
    sig  = request.headers.get("X-Webhook-Secret", "")

    try:
        trade = await ingestion_svc.ingest(body, sig)
    except WebhookAuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc))
    except DuplicateTradeError:
        # Idempotent — return 202 so the bot doesn't retry forever
        return {"status": "duplicate", "accepted": True}

    # Fire-and-forget: enqueue NAV recalculation in Celery worker
    recalculate_nav_after_trade.delay(str(trade.id))

    return {"status": "accepted", "trade_id": str(trade.id)}
