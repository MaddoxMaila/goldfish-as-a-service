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

from api.domain.fund import NAVEventType, NAVRecord
from api.domain.trade import PlatformTrade
from api.domain.user import User, UserRole, UserStatus
from api.repositories.nav_repo import AbstractNAVRepository
from api.repositories.trade_repo import AbstractTradeRepository
from api.repositories.user_repo import AbstractUserRepository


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
