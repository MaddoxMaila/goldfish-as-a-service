"""
SQLAlchemy-backed repository implementations.

Each class wraps an AsyncSession and translates between raw DB rows and
domain dataclasses using SQLAlchemy Core (text queries) so the domain
layer stays free of ORM dependencies.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.domain.deposit import Deposit, DepositStatus
from api.domain.position import OpenPosition
from api.domain.fund import NAVEventType, NAVRecord
from api.domain.holding import Holding, HoldingLedgerEntry, LedgerReason
from api.domain.trade import PlatformTrade
from api.domain.user import User, UserRole, UserStatus
from api.domain.withdrawal import WithdrawalRequest, WithdrawalStatus
from api.repositories.deposit_repo import AbstractDepositRepository
from api.repositories.holding_repo import AbstractHoldingRepository
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.trade_repo import AbstractTradeRepository
from api.repositories.user_repo import AbstractUserRepository
from api.repositories.withdrawal_repo import AbstractWithdrawalRepository


# ── Helpers ───────────────────────────────────────────────────────────────────

def _utc(dt: datetime) -> datetime:
    """Ensure datetime is UTC-aware."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


# ── User ──────────────────────────────────────────────────────────────────────

class SQLUserRepository(AbstractUserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, id: UUID) -> User | None:
        row = (await self._s.execute(
            text("SELECT * FROM users WHERE id = :id"),
            {"id": str(id)},
        )).mappings().first()
        return _user(row) if row else None

    async def get_by_email(self, email: str) -> User | None:
        row = (await self._s.execute(
            text("SELECT * FROM users WHERE email = :email"),
            {"email": email},
        )).mappings().first()
        return _user(row) if row else None

    async def save(self, user: User) -> User:
        await self._s.execute(text("""
            INSERT INTO users (id, email, hashed_pw, role, status, created_at, updated_at)
            VALUES (:id, :email, :hashed_pw, :role, :status, :created_at, :updated_at)
            ON CONFLICT (id) DO UPDATE SET
                email      = EXCLUDED.email,
                hashed_pw  = EXCLUDED.hashed_pw,
                role       = EXCLUDED.role,
                status     = EXCLUDED.status,
                updated_at = EXCLUDED.updated_at
        """), {
            "id":         str(user.id),
            "email":      user.email,
            "hashed_pw":  user.hashed_pw,
            "role":       user.role.value,
            "status":     user.status.value,
            "created_at": user.created_at,
            "updated_at": user.updated_at,
        })
        await self._s.commit()
        return user

    async def list_all(self, offset: int = 0, limit: int = 50) -> list[User]:
        rows = (await self._s.execute(
            text("SELECT * FROM users ORDER BY created_at DESC LIMIT :limit OFFSET :offset"),
            {"limit": limit, "offset": offset},
        )).mappings().all()
        return [_user(r) for r in rows]


def _user(row) -> User:
    return User(
        id=UUID(str(row["id"])),
        email=row["email"],
        hashed_pw=row["hashed_pw"],
        role=UserRole(row["role"]),
        status=UserStatus(row["status"]),
        created_at=_utc(row["created_at"]),
        updated_at=_utc(row["updated_at"]),
    )


# ── Trade ─────────────────────────────────────────────────────────────────────

class SQLTradeRepository(AbstractTradeRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, id: UUID) -> PlatformTrade | None:
        row = (await self._s.execute(
            text("SELECT * FROM platform_trades WHERE id = :id"),
            {"id": str(id)},
        )).mappings().first()
        return _trade(row) if row else None

    async def get_by_bot_trade_id(self, bot_trade_id: str) -> PlatformTrade | None:
        row = (await self._s.execute(
            text("SELECT * FROM platform_trades WHERE bot_trade_id = :btid"),
            {"btid": bot_trade_id},
        )).mappings().first()
        return _trade(row) if row else None

    async def save(self, trade: PlatformTrade) -> PlatformTrade:
        await self._s.execute(text("""
            INSERT INTO platform_trades (
                id, bot_trade_id, symbol, side, entry_price, exit_price,
                amount, leverage, margin_usdt, pnl_cash_net, fees_paid_usdt,
                exit_reason, opened_at, closed_at, received_at
            ) VALUES (
                :id, :bot_trade_id, :symbol, :side, :entry_price, :exit_price,
                :amount, :leverage, :margin_usdt, :pnl_cash_net, :fees_paid_usdt,
                :exit_reason, :opened_at, :closed_at, :received_at
            )
            ON CONFLICT (id) DO NOTHING
        """), {
            "id":            str(trade.id),
            "bot_trade_id":  trade.bot_trade_id,
            "symbol":        trade.symbol,
            "side":          trade.side,
            "entry_price":   str(trade.entry_price),
            "exit_price":    str(trade.exit_price),
            "amount":        str(trade.amount),
            "leverage":      trade.leverage,
            "margin_usdt":   str(trade.margin_usdt),
            "pnl_cash_net":  str(trade.pnl_cash_net),
            "fees_paid_usdt": str(trade.fees_paid_usdt),
            "exit_reason":   trade.exit_reason,
            "opened_at":     trade.opened_at,
            "closed_at":     trade.closed_at,
            "received_at":   trade.received_at,
        })
        await self._s.commit()
        return trade

    async def list_history(
        self,
        from_dt: datetime | None = None,
        to_dt: datetime | None = None,
        symbol: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[PlatformTrade]:
        clauses = ["1=1"]
        params: dict = {"limit": limit, "offset": offset}
        if from_dt:
            clauses.append("closed_at >= :from_dt")
            params["from_dt"] = from_dt
        if to_dt:
            clauses.append("closed_at <= :to_dt")
            params["to_dt"] = to_dt
        if symbol:
            clauses.append("symbol = :symbol")
            params["symbol"] = symbol

        where = " AND ".join(clauses)
        rows = (await self._s.execute(
            text(f"SELECT * FROM platform_trades WHERE {where} ORDER BY closed_at DESC LIMIT :limit OFFSET :offset"),
            params,
        )).mappings().all()
        return [_trade(r) for r in rows]


def _trade(row) -> PlatformTrade:
    return PlatformTrade(
        id=UUID(str(row["id"])),
        bot_trade_id=row["bot_trade_id"],
        symbol=row["symbol"],
        side=row["side"],
        entry_price=Decimal(str(row["entry_price"])),
        exit_price=Decimal(str(row["exit_price"])),
        amount=Decimal(str(row["amount"])),
        leverage=int(row["leverage"]),
        margin_usdt=Decimal(str(row["margin_usdt"])),
        pnl_cash_net=Decimal(str(row["pnl_cash_net"])),
        fees_paid_usdt=Decimal(str(row["fees_paid_usdt"])),
        exit_reason=row["exit_reason"],
        opened_at=_utc(row["opened_at"]),
        closed_at=_utc(row["closed_at"]),
        received_at=_utc(row["received_at"]),
    )


# ── NAV ───────────────────────────────────────────────────────────────────────

class SQLNAVRepository(AbstractNAVRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_latest(self) -> NAVRecord | None:
        row = (await self._s.execute(
            text("SELECT * FROM nav_records ORDER BY created_at DESC LIMIT 1"),
        )).mappings().first()
        return _nav(row) if row else None

    async def insert(self, record: NAVRecord) -> NAVRecord:
        await self._s.execute(text("""
            INSERT INTO nav_records (
                id, nav_per_unit, total_pool_usdt, total_units,
                triggering_trade_id, event_type, created_at
            ) VALUES (
                :id, :nav_per_unit, :total_pool_usdt, :total_units,
                :triggering_trade_id, :event_type, :created_at
            )
        """), {
            "id":                  str(record.id),
            "nav_per_unit":        str(record.nav_per_unit),
            "total_pool_usdt":     str(record.total_pool_usdt),
            "total_units":         str(record.total_units),
            "triggering_trade_id": str(record.triggering_trade_id) if record.triggering_trade_id else None,
            "event_type":          record.event_type.value,
            "created_at":          record.created_at,
        })
        await self._s.commit()
        return record

    async def list_history(
        self, from_dt: datetime, to_dt: datetime
    ) -> list[NAVRecord]:
        rows = (await self._s.execute(
            text("""
                SELECT * FROM nav_records
                WHERE created_at BETWEEN :from_dt AND :to_dt
                ORDER BY created_at ASC
            """),
            {"from_dt": from_dt, "to_dt": to_dt},
        )).mappings().all()
        return [_nav(r) for r in rows]


def _nav(row) -> NAVRecord:
    return NAVRecord(
        id=UUID(str(row["id"])),
        nav_per_unit=Decimal(str(row["nav_per_unit"])),
        total_pool_usdt=Decimal(str(row["total_pool_usdt"])),
        total_units=Decimal(str(row["total_units"])),
        triggering_trade_id=UUID(str(row["triggering_trade_id"])) if row["triggering_trade_id"] else None,
        event_type=NAVEventType(row["event_type"]),
        created_at=_utc(row["created_at"]),
    )


# ── Holding ───────────────────────────────────────────────────────────────────

class SQLHoldingRepository(AbstractHoldingRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_user(self, user_id: UUID) -> Holding | None:
        row = (await self._s.execute(
            text("SELECT * FROM holdings WHERE user_id = :uid"),
            {"uid": str(user_id)},
        )).mappings().first()
        return _holding(row) if row else None

    async def save(self, holding: Holding) -> Holding:
        await self._s.execute(text("""
            INSERT INTO holdings (id, user_id, units, created_at, updated_at)
            VALUES (:id, :user_id, :units, :created_at, :updated_at)
            ON CONFLICT (user_id) DO UPDATE SET
                units      = EXCLUDED.units,
                updated_at = EXCLUDED.updated_at
        """), {
            "id":         str(holding.id),
            "user_id":    str(holding.user_id),
            "units":      str(holding.units),
            "created_at": holding.created_at,
            "updated_at": holding.updated_at,
        })
        await self._s.commit()
        return holding

    async def append_ledger(self, entry: HoldingLedgerEntry) -> HoldingLedgerEntry:
        await self._s.execute(text("""
            INSERT INTO holding_ledger
                (id, user_id, delta_units, nav_per_unit, usdt_amount, reason, related_id, created_at)
            VALUES
                (:id, :user_id, :delta_units, :nav_per_unit, :usdt_amount, :reason, :related_id, :created_at)
        """), {
            "id":           str(entry.id),
            "user_id":      str(entry.user_id),
            "delta_units":  str(entry.delta_units),
            "nav_per_unit": str(entry.nav_per_unit),
            "usdt_amount":  str(entry.usdt_amount),
            "reason":       entry.reason.value,
            "related_id":   str(entry.related_id) if entry.related_id else None,
            "created_at":   entry.created_at,
        })
        await self._s.commit()
        return entry

    async def list_ledger(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[HoldingLedgerEntry]:
        rows = (await self._s.execute(
            text("""
                SELECT * FROM holding_ledger
                WHERE user_id = :uid
                ORDER BY created_at DESC
                LIMIT :limit OFFSET :offset
            """),
            {"uid": str(user_id), "limit": limit, "offset": offset},
        )).mappings().all()
        return [_ledger_entry(r) for r in rows]

    async def list_all_holdings(self) -> list[Holding]:
        rows = (await self._s.execute(
            text("SELECT * FROM holdings ORDER BY units DESC"),
        )).mappings().all()
        return [_holding(r) for r in rows]


def _holding(row) -> Holding:
    return Holding(
        id=UUID(str(row["id"])),
        user_id=UUID(str(row["user_id"])),
        units=Decimal(str(row["units"])),
        created_at=_utc(row["created_at"]),
        updated_at=_utc(row["updated_at"]),
    )


def _ledger_entry(row) -> HoldingLedgerEntry:
    return HoldingLedgerEntry(
        id=UUID(str(row["id"])),
        user_id=UUID(str(row["user_id"])),
        delta_units=Decimal(str(row["delta_units"])),
        nav_per_unit=Decimal(str(row["nav_per_unit"])),
        usdt_amount=Decimal(str(row["usdt_amount"])),
        reason=LedgerReason(row["reason"]),
        related_id=UUID(str(row["related_id"])) if row["related_id"] else None,
        created_at=_utc(row["created_at"]),
    )


# ── Deposit ───────────────────────────────────────────────────────────────────

class SQLDepositRepository(AbstractDepositRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, id: UUID) -> Deposit | None:
        row = (await self._s.execute(
            text("SELECT * FROM deposits WHERE id = :id"),
            {"id": str(id)},
        )).mappings().first()
        return _deposit(row) if row else None

    async def save(self, deposit: Deposit) -> Deposit:
        await self._s.execute(text("""
            INSERT INTO deposits (
                id, user_id, usdt_amount, status, tx_reference,
                units_issued, nav_per_unit_at_issue, confirmed_at, created_at
            ) VALUES (
                :id, :user_id, :usdt_amount, :status, :tx_reference,
                :units_issued, :nav_per_unit_at_issue, :confirmed_at, :created_at
            )
            ON CONFLICT (id) DO UPDATE SET
                status                = EXCLUDED.status,
                tx_reference          = EXCLUDED.tx_reference,
                units_issued          = EXCLUDED.units_issued,
                nav_per_unit_at_issue = EXCLUDED.nav_per_unit_at_issue,
                confirmed_at          = EXCLUDED.confirmed_at
        """), {
            "id":                   str(deposit.id),
            "user_id":              str(deposit.user_id),
            "usdt_amount":          str(deposit.usdt_amount),
            "status":               deposit.status.value,
            "tx_reference":         deposit.tx_reference,
            "units_issued":         str(deposit.units_issued) if deposit.units_issued is not None else None,
            "nav_per_unit_at_issue": str(deposit.nav_per_unit_at_issue) if deposit.nav_per_unit_at_issue is not None else None,
            "confirmed_at":         deposit.confirmed_at,
            "created_at":           deposit.created_at,
        })
        await self._s.commit()
        return deposit

    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[Deposit]:
        rows = (await self._s.execute(
            text("""
                SELECT * FROM deposits WHERE user_id = :uid
                ORDER BY created_at DESC LIMIT :limit OFFSET :offset
            """),
            {"uid": str(user_id), "limit": limit, "offset": offset},
        )).mappings().all()
        return [_deposit(r) for r in rows]

    async def list_by_status(self, status: DepositStatus) -> list[Deposit]:
        rows = (await self._s.execute(
            text("SELECT * FROM deposits WHERE status = :status ORDER BY created_at ASC"),
            {"status": status.value},
        )).mappings().all()
        return [_deposit(r) for r in rows]


def _deposit(row) -> Deposit:
    return Deposit(
        id=UUID(str(row["id"])),
        user_id=UUID(str(row["user_id"])),
        usdt_amount=Decimal(str(row["usdt_amount"])),
        status=DepositStatus(row["status"]),
        tx_reference=row["tx_reference"],
        units_issued=Decimal(str(row["units_issued"])) if row["units_issued"] is not None else None,
        nav_per_unit_at_issue=Decimal(str(row["nav_per_unit_at_issue"])) if row["nav_per_unit_at_issue"] is not None else None,
        confirmed_at=_utc(row["confirmed_at"]) if row["confirmed_at"] else None,
        created_at=_utc(row["created_at"]),
    )


# ── Withdrawal ────────────────────────────────────────────────────────────────

class SQLWithdrawalRepository(AbstractWithdrawalRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get(self, id: UUID) -> WithdrawalRequest | None:
        row = (await self._s.execute(
            text("SELECT * FROM withdrawal_requests WHERE id = :id"),
            {"id": str(id)},
        )).mappings().first()
        return _withdrawal(row) if row else None

    async def save(self, wr: WithdrawalRequest) -> WithdrawalRequest:
        await self._s.execute(text("""
            INSERT INTO withdrawal_requests (
                id, user_id, units_requested, usdt_estimate, usdt_paid,
                nav_per_unit_at_request, nav_per_unit_at_completion,
                status, admin_notes, processed_at, created_at
            ) VALUES (
                :id, :user_id, :units_requested, :usdt_estimate, :usdt_paid,
                :nav_per_unit_at_request, :nav_per_unit_at_completion,
                :status, :admin_notes, :processed_at, :created_at
            )
            ON CONFLICT (id) DO UPDATE SET
                status                      = EXCLUDED.status,
                usdt_paid                   = EXCLUDED.usdt_paid,
                nav_per_unit_at_completion  = EXCLUDED.nav_per_unit_at_completion,
                admin_notes                 = EXCLUDED.admin_notes,
                processed_at                = EXCLUDED.processed_at
        """), {
            "id":                        str(wr.id),
            "user_id":                   str(wr.user_id),
            "units_requested":           str(wr.units_requested),
            "usdt_estimate":             str(wr.usdt_estimate),
            "usdt_paid":                 str(wr.usdt_paid) if wr.usdt_paid is not None else None,
            "nav_per_unit_at_request":   str(wr.nav_per_unit_at_request),
            "nav_per_unit_at_completion": str(wr.nav_per_unit_at_completion) if wr.nav_per_unit_at_completion is not None else None,
            "status":                    wr.status.value,
            "admin_notes":               wr.admin_notes,
            "processed_at":              wr.processed_at,
            "created_at":                wr.created_at,
        })
        await self._s.commit()
        return wr

    async def list_by_user(
        self, user_id: UUID, offset: int = 0, limit: int = 50
    ) -> list[WithdrawalRequest]:
        rows = (await self._s.execute(
            text("""
                SELECT * FROM withdrawal_requests WHERE user_id = :uid
                ORDER BY created_at DESC LIMIT :limit OFFSET :offset
            """),
            {"uid": str(user_id), "limit": limit, "offset": offset},
        )).mappings().all()
        return [_withdrawal(r) for r in rows]

    async def list_by_status(self, status: WithdrawalStatus) -> list[WithdrawalRequest]:
        rows = (await self._s.execute(
            text("SELECT * FROM withdrawal_requests WHERE status = :status ORDER BY created_at ASC"),
            {"status": status.value},
        )).mappings().all()
        return [_withdrawal(r) for r in rows]


# ── Open Positions ────────────────────────────────────────────────────────────

class SQLOpenPositionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def list_all(self) -> list[OpenPosition]:
        rows = (await self._s.execute(
            text("SELECT * FROM open_positions ORDER BY opened_at DESC"),
        )).mappings().all()
        return [_position(r) for r in rows]

    async def get_by_bot_trade_id(self, bot_trade_id: str) -> OpenPosition | None:
        row = (await self._s.execute(
            text("SELECT * FROM open_positions WHERE bot_trade_id = :btid"),
            {"btid": bot_trade_id},
        )).mappings().first()
        return _position(row) if row else None

    async def save(self, pos: OpenPosition) -> OpenPosition:
        await self._s.execute(text("""
            INSERT INTO open_positions
                (id, bot_trade_id, symbol, side, entry_price, amount, leverage, margin_usdt, opened_at, received_at)
            VALUES
                (:id, :bot_trade_id, :symbol, :side, :entry_price, :amount, :leverage, :margin_usdt, :opened_at, :received_at)
            ON CONFLICT (bot_trade_id) DO NOTHING
        """), {
            "id":           str(pos.id),
            "bot_trade_id": pos.bot_trade_id,
            "symbol":       pos.symbol,
            "side":         pos.side,
            "entry_price":  str(pos.entry_price),
            "amount":       str(pos.amount),
            "leverage":     pos.leverage,
            "margin_usdt":  str(pos.margin_usdt),
            "opened_at":    pos.opened_at,
            "received_at":  pos.received_at,
        })
        await self._s.commit()
        return pos

    async def delete_by_bot_trade_id(self, bot_trade_id: str) -> None:
        await self._s.execute(
            text("DELETE FROM open_positions WHERE bot_trade_id = :btid"),
            {"btid": bot_trade_id},
        )
        await self._s.commit()


def _position(row) -> OpenPosition:
    return OpenPosition(
        id=UUID(str(row["id"])),
        bot_trade_id=row["bot_trade_id"],
        symbol=row["symbol"],
        side=row["side"],
        entry_price=Decimal(str(row["entry_price"])),
        amount=Decimal(str(row["amount"])),
        leverage=int(row["leverage"]),
        margin_usdt=Decimal(str(row["margin_usdt"])),
        opened_at=_utc(row["opened_at"]),
        received_at=_utc(row["received_at"]),
    )


def _withdrawal(row) -> WithdrawalRequest:
    return WithdrawalRequest(
        id=UUID(str(row["id"])),
        user_id=UUID(str(row["user_id"])),
        units_requested=Decimal(str(row["units_requested"])),
        usdt_estimate=Decimal(str(row["usdt_estimate"])),
        usdt_paid=Decimal(str(row["usdt_paid"])) if row["usdt_paid"] is not None else None,
        nav_per_unit_at_request=Decimal(str(row["nav_per_unit_at_request"])),
        nav_per_unit_at_completion=Decimal(str(row["nav_per_unit_at_completion"])) if row["nav_per_unit_at_completion"] is not None else None,
        status=WithdrawalStatus(row["status"]),
        admin_notes=row["admin_notes"],
        processed_at=_utc(row["processed_at"]) if row["processed_at"] else None,
        created_at=_utc(row["created_at"]),
    )
