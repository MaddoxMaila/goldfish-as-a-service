from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, field_validator


class TradeClosedPayload(BaseModel):
    bot_trade_id:   str
    symbol:         str
    side:           str
    entry_price:    Decimal
    exit_price:     Decimal
    amount:         Decimal
    leverage:       int
    margin_usdt:    Decimal
    pnl_cash_net:   Decimal
    fees_paid_usdt: Decimal
    exit_reason:    str
    opened_at:      datetime
    closed_at:      datetime

    @field_validator("side")
    @classmethod
    def validate_side(cls, v: str) -> str:
        v = v.upper()
        if v not in ("LONG", "SHORT"):
            raise ValueError("side must be LONG or SHORT")
        return v
