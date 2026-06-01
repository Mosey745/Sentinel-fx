from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from backend.app.schemas.common import OrmBaseModel


class TradeCreateRequest(BaseModel):
    symbol: str
    timeframe: str
    side: Literal["buy", "sell"]
    entry_price: float
    stop_loss: float
    take_profit: float
    partial_take_profit: float | None = None
    strategy: str = "multi-factor"
    risk_pct: float = Field(default=1.0, gt=0, le=5)
    metadata_json: dict = Field(default_factory=dict)


class TradeUpdateRequest(BaseModel):
    stop_loss: float | None = None
    take_profit: float | None = None
    trailing_stop: float | None = None
    partial_take_profit: float | None = None
    notes: str | None = None


class TradeResponse(OrmBaseModel):
    id: str
    symbol: str
    timeframe: str
    side: str
    status: str
    mode: str
    quantity: float
    entry_price: float
    exit_price: float | None = None
    stop_loss: float
    take_profit: float
    trailing_stop: float | None = None
    partial_take_profit: float | None = None
    spread: float | None = None
    pnl: float | None = None
    strategy: str
    broker_ticket: int | None = None
    ai_confidence: float | None = None
    source_signal_id: str | None = None
    metadata_json: dict
    notes: str | None = None
    opened_at: datetime
    closed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class TradeCloseRequest(BaseModel):
    volume: float | None = Field(default=None, gt=0)
    reason: str = "manual_close"


class TradeSyncResponse(BaseModel):
    synced: int
    updated: int
    closed: int
    partial: int


class BrokerPositionResponse(BaseModel):
    ticket: int
    symbol: str
    type: int
    volume: float
    price_open: float
    price_current: float
    sl: float
    tp: float
    profit: float
    swap: float
    comment: str
    time: datetime


class TradingDecision(BaseModel):
    approved: bool
    reason: str
    size: float
    risk_amount: float
    slippage_limit: float
