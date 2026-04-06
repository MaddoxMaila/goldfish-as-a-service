"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-04-06
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Users ─────────────────────────────────────────────────────────────────
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    op.execute("""
        CREATE TABLE users (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email       TEXT UNIQUE NOT NULL,
            hashed_pw   TEXT NOT NULL,
            role        TEXT NOT NULL DEFAULT 'user'
                            CHECK (role IN ('user', 'admin')),
            status      TEXT NOT NULL DEFAULT 'active'
                            CHECK (status IN ('active', 'suspended', 'pending_kyc')),
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_users_email ON users(email)")

    # ── Platform trades (mirrored from bot) ───────────────────────────────────
    op.execute("""
        CREATE TABLE platform_trades (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            bot_trade_id    TEXT UNIQUE NOT NULL,
            symbol          TEXT NOT NULL,
            side            TEXT NOT NULL CHECK (side IN ('LONG', 'SHORT')),
            entry_price     NUMERIC(20,8) NOT NULL,
            exit_price      NUMERIC(20,8) NOT NULL,
            amount          NUMERIC(20,8) NOT NULL,
            leverage        INT NOT NULL,
            margin_usdt     NUMERIC(20,8) NOT NULL,
            pnl_cash_net    NUMERIC(20,8) NOT NULL,
            fees_paid_usdt  NUMERIC(20,8) NOT NULL,
            exit_reason     TEXT NOT NULL,
            opened_at       TIMESTAMPTZ NOT NULL,
            closed_at       TIMESTAMPTZ NOT NULL,
            received_at     TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_trades_closed_at ON platform_trades(closed_at DESC)")
    op.execute("CREATE INDEX idx_trades_symbol ON platform_trades(symbol)")

    # ── NAV records ───────────────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE nav_records (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            nav_per_unit        NUMERIC(20,8) NOT NULL,
            total_pool_usdt     NUMERIC(20,8) NOT NULL,
            total_units         NUMERIC(20,8) NOT NULL,
            triggering_trade_id UUID REFERENCES platform_trades(id),
            event_type          TEXT NOT NULL
                                    CHECK (event_type IN ('genesis','trade','deposit','withdrawal','fee')),
            created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_nav_created_at ON nav_records(created_at DESC)")

    # ── Holdings (current state per user) ─────────────────────────────────────
    op.execute("""
        CREATE TABLE holdings (
            id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id     UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            units       NUMERIC(20,8) NOT NULL DEFAULT 0
                            CHECK (units >= 0),
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE(user_id)
        )
    """)

    # ── Holding ledger (append-only audit trail) ──────────────────────────────
    op.execute("""
        CREATE TABLE holding_ledger (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id         UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            delta_units     NUMERIC(20,8) NOT NULL,
            nav_per_unit    NUMERIC(20,8) NOT NULL,
            usdt_amount     NUMERIC(20,8) NOT NULL,
            reason          TEXT NOT NULL
                                CHECK (reason IN ('deposit','withdrawal','fee_deduction')),
            related_id      UUID,
            created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_ledger_user ON holding_ledger(user_id, created_at DESC)")

    # ── Deposits ──────────────────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE deposits (
            id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            usdt_amount             NUMERIC(20,8) NOT NULL CHECK (usdt_amount > 0),
            status                  TEXT NOT NULL DEFAULT 'pending'
                                        CHECK (status IN ('pending','confirmed','rejected')),
            tx_reference            TEXT,
            units_issued            NUMERIC(20,8),
            nav_per_unit_at_issue   NUMERIC(20,8),
            created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
            confirmed_at            TIMESTAMPTZ
        )
    """)
    op.execute("CREATE INDEX idx_deposits_user ON deposits(user_id, created_at DESC)")
    op.execute("CREATE INDEX idx_deposits_status ON deposits(status)")

    # ── Withdrawal requests ───────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE withdrawal_requests (
            id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id                     UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            units_requested             NUMERIC(20,8) NOT NULL CHECK (units_requested > 0),
            usdt_estimate               NUMERIC(20,8) NOT NULL,
            usdt_paid                   NUMERIC(20,8),
            nav_per_unit_at_request     NUMERIC(20,8) NOT NULL,
            nav_per_unit_at_completion  NUMERIC(20,8),
            status                      TEXT NOT NULL DEFAULT 'pending'
                                            CHECK (status IN
                                                ('pending','approved','processing',
                                                 'completed','rejected')),
            admin_notes                 TEXT,
            created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
            processed_at                TIMESTAMPTZ
        )
    """)
    op.execute("CREATE INDEX idx_wr_user ON withdrawal_requests(user_id, created_at DESC)")
    op.execute("CREATE INDEX idx_wr_status ON withdrawal_requests(status)")

    # ── High water marks ──────────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE high_water_marks (
            id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id          UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            hwm_nav_per_unit NUMERIC(20,8) NOT NULL,
            updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
            UNIQUE(user_id)
        )
    """)

    # ── Performance fee accruals ──────────────────────────────────────────────
    op.execute("""
        CREATE TABLE performance_fee_accruals (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id             UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            units_charged       NUMERIC(20,8) NOT NULL,
            nav_per_unit        NUMERIC(20,8) NOT NULL,
            usdt_value          NUMERIC(20,8) NOT NULL,
            period_start_nav    NUMERIC(20,8) NOT NULL,
            period_end_nav      NUMERIC(20,8) NOT NULL,
            created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_fee_user ON performance_fee_accruals(user_id, created_at DESC)")

    # ── Refresh token blacklist ────────────────────────────────────────────────
    op.execute("""
        CREATE TABLE token_blacklist (
            jti         TEXT PRIMARY KEY,
            expires_at  TIMESTAMPTZ NOT NULL
        )
    """)
    op.execute("CREATE INDEX idx_token_bl_expires ON token_blacklist(expires_at)")

    # ── updated_at trigger ────────────────────────────────────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN NEW.updated_at = now(); RETURN NEW; END;
        $$ LANGUAGE plpgsql
    """)
    for tbl in ("users", "holdings"):
        op.execute(f"""
            CREATE TRIGGER trg_{tbl}_updated_at
            BEFORE UPDATE ON {tbl}
            FOR EACH ROW EXECUTE FUNCTION set_updated_at()
        """)


def downgrade() -> None:
    for tbl in ("users", "holdings"):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{tbl}_updated_at ON {tbl}")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at")
    for tbl in [
        "token_blacklist", "performance_fee_accruals", "high_water_marks",
        "withdrawal_requests", "deposits", "holding_ledger", "holdings",
        "nav_records", "platform_trades", "users",
    ]:
        op.execute(f"DROP TABLE IF EXISTS {tbl} CASCADE")
