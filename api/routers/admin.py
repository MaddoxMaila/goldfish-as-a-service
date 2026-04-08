from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from api.dependencies import (
    get_admin_user,
    get_deposit_repo,
    get_holding_repo,
    get_nav_repo,
    get_trade_repo,
    get_user_repo,
    get_withdrawal_repo,
)
from api.repositories.trade_repo import AbstractTradeRepository
from api.services.nav_service import NAVService
from api.domain.deposit import Deposit, DepositStatus
from api.domain.holding import Holding, HoldingLedgerEntry, LedgerReason
from api.domain.user import User
from api.domain.withdrawal import WithdrawalStatus
from api.repositories.deposit_repo import AbstractDepositRepository
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.user_repo import AbstractUserRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository

router = APIRouter(prefix="/admin", tags=["admin"])


# ── Summary ───────────────────────────────────────────────────────────────────

@router.get("/summary")
async def admin_summary(
    _:               Annotated[User, Depends(get_admin_user)],
    nav_repo:        Annotated[AbstractNAVRepository,     Depends(get_nav_repo)],
    user_repo:       Annotated[AbstractUserRepository,    Depends(get_user_repo)],
    deposit_repo:    Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
) -> dict:
    nav      = await nav_repo.get_latest()
    users    = await user_repo.list_all(limit=10000)
    pending_deps = await deposit_repo.list_by_status(DepositStatus.PENDING)
    pending_wrs  = await withdrawal_repo.list_by_status(WithdrawalStatus.PENDING)

    return {
        "total_pool_usdt":      str(nav.total_pool_usdt) if nav else "0",
        "nav_per_unit":         str(nav.nav_per_unit)    if nav else "1",
        "total_units":          str(nav.total_units)     if nav else "0",
        "total_users":          len(users),
        "pending_deposits":     len(pending_deps),
        "pending_withdrawals":  len(pending_wrs),
    }


# ── NAV backfill ─────────────────────────────────────────────────────────────

@router.post("/backfill-nav", status_code=status.HTTP_200_OK)
async def backfill_nav(
    _:           Annotated[User, Depends(get_admin_user)],
    nav_repo:    Annotated[AbstractNAVRepository,    Depends(get_nav_repo)],
    trade_repo:  Annotated[AbstractTradeRepository,  Depends(get_trade_repo)],
) -> dict:
    """
    Replay all closed trades in chronological order to rebuild the NAV history.
    Idempotent: trades whose nav_record already exists are skipped via
    the triggering_trade_id uniqueness on nav_records (INSERT … ON CONFLICT).
    Safe to call multiple times.
    """
    from sqlalchemy import text
    from api.infrastructure.database import get_db

    nav_svc = NAVService(nav_repo)
    await nav_svc.create_genesis()

    # Fetch all trades ordered by closed_at asc
    trades = await trade_repo.list_history(limit=100_000)
    trades.sort(key=lambda t: t.closed_at)

    processed = 0
    skipped   = 0
    for trade in trades:
        # Skip if this trade already has a nav record
        existing = (await nav_repo._s.execute(  # type: ignore[attr-defined]
            text("SELECT 1 FROM nav_records WHERE triggering_trade_id = :tid"),
            {"tid": str(trade.id)},
        )).first()
        if existing:
            skipped += 1
            continue
        await nav_svc.recalculate_after_trade(trade)
        processed += 1

    return {"processed": processed, "skipped": skipped, "total": len(trades)}


# ── Deposits ──────────────────────────────────────────────────────────────────

@router.get("/deposits")
async def list_deposits(
    _:            Annotated[User, Depends(get_admin_user)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
    status: str = "pending",
) -> list[dict]:
    try:
        ds = DepositStatus(status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    deposits = await deposit_repo.list_by_status(ds)
    return [_deposit_dict(d) for d in deposits]


class ConfirmDepositBody(BaseModel):
    tx_reference: str


@router.post("/deposits/{deposit_id}/confirm", status_code=status.HTTP_200_OK)
async def confirm_deposit(
    deposit_id:   str,
    body:         ConfirmDepositBody,
    _:            Annotated[User, Depends(get_admin_user)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
    nav_repo:     Annotated[AbstractNAVRepository,     Depends(get_nav_repo)],
    holding_repo: Annotated[AbstractHoldingRepository, Depends(get_holding_repo)],
) -> dict:
    from uuid import UUID
    from decimal import Decimal

    dep = await deposit_repo.get(UUID(deposit_id))
    if not dep:
        raise HTTPException(status_code=404, detail="Deposit not found")
    if dep.status != DepositStatus.PENDING:
        raise HTTPException(status_code=409, detail=f"Deposit is already {dep.status.value}")

    nav = await nav_repo.get_latest()
    nav_per_unit = nav.nav_per_unit if nav else Decimal("1")
    units_issued = (dep.usdt_amount / nav_per_unit).quantize(Decimal("0.00000001"))

    dep.confirm(units_issued=units_issued, nav_per_unit=nav_per_unit, tx_reference=body.tx_reference)
    await deposit_repo.save(dep)

    # Update holding
    holding = await holding_repo.get_by_user(dep.user_id)
    if not holding:
        holding = Holding(user_id=dep.user_id)
    holding.mint(units_issued)
    await holding_repo.save(holding)
    await holding_repo.append_ledger(HoldingLedgerEntry(
        user_id=dep.user_id,
        delta_units=units_issued,
        nav_per_unit=nav_per_unit,
        usdt_amount=dep.usdt_amount,
        reason=LedgerReason.DEPOSIT,
        related_id=dep.id,
    ))

    return {"status": "confirmed", "units_issued": str(units_issued)}


@router.post("/deposits/{deposit_id}/reject", status_code=status.HTTP_200_OK)
async def reject_deposit(
    deposit_id:   str,
    _:            Annotated[User, Depends(get_admin_user)],
    deposit_repo: Annotated[AbstractDepositRepository, Depends(get_deposit_repo)],
) -> dict:
    from uuid import UUID
    dep = await deposit_repo.get(UUID(deposit_id))
    if not dep:
        raise HTTPException(status_code=404, detail="Deposit not found")
    dep.reject()
    await deposit_repo.save(dep)
    return {"status": "rejected"}


# ── Withdrawals ───────────────────────────────────────────────────────────────

@router.get("/withdrawals")
async def list_withdrawals(
    _:               Annotated[User, Depends(get_admin_user)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
    status: str = "pending",
) -> list[dict]:
    try:
        ws = WithdrawalStatus(status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    withdrawals = await withdrawal_repo.list_by_status(ws)
    return [_withdrawal_dict(w) for w in withdrawals]


@router.post("/withdrawals/{withdrawal_id}/approve", status_code=status.HTTP_200_OK)
async def approve_withdrawal(
    withdrawal_id:   str,
    _:               Annotated[User, Depends(get_admin_user)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
) -> dict:
    from uuid import UUID
    wr = await withdrawal_repo.get(UUID(withdrawal_id))
    if not wr:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    wr.approve()
    await withdrawal_repo.save(wr)
    return {"status": "approved"}


@router.post("/withdrawals/{withdrawal_id}/reject", status_code=status.HTTP_200_OK)
async def reject_withdrawal(
    withdrawal_id:   str,
    _:               Annotated[User, Depends(get_admin_user)],
    withdrawal_repo: Annotated[AbstractWithdrawalRepository, Depends(get_withdrawal_repo)],
) -> dict:
    from uuid import UUID
    wr = await withdrawal_repo.get(UUID(withdrawal_id))
    if not wr:
        raise HTTPException(status_code=404, detail="Withdrawal not found")
    wr.reject()
    await withdrawal_repo.save(wr)
    return {"status": "rejected"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _deposit_dict(d: Deposit) -> dict:
    return {
        "id":          str(d.id),
        "user_id":     str(d.user_id),
        "usdt_amount": str(d.usdt_amount),
        "status":      d.status.value,
        "created_at":  d.created_at.isoformat(),
    }


def _withdrawal_dict(w) -> dict:
    return {
        "id":               str(w.id),
        "user_id":          str(w.user_id),
        "units_requested":  str(w.units_requested),
        "usdt_estimate":    str(w.usdt_estimate),
        "status":           w.status.value,
        "created_at":       w.created_at.isoformat(),
    }
