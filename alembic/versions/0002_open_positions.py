"""Add open_positions table

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-06
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE open_positions (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            bot_trade_id    TEXT UNIQUE NOT NULL,
            symbol          TEXT NOT NULL,
            side            TEXT NOT NULL CHECK (side IN ('LONG', 'SHORT')),
            entry_price     NUMERIC(20,8) NOT NULL,
            amount          NUMERIC(20,8) NOT NULL,
            leverage        INT NOT NULL,
            margin_usdt     NUMERIC(20,8) NOT NULL,
            opened_at       TIMESTAMPTZ NOT NULL,
            received_at     TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX idx_open_positions_symbol ON open_positions(symbol)")
    op.execute("CREATE INDEX idx_open_positions_opened_at ON open_positions(opened_at DESC)")


def downgrade() -> None:
    op.execute("DROP TABLE open_positions")
