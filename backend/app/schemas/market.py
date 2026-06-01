from datetime import datetime

from pydantic import BaseModel, Field

from backend.app.schemas.common import OrmBaseModel


class CandleResponse(OrmBaseModel):
    id: str
    symbol: str
    timeframe: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: int
    spread: float | None = None
    real_volume: int | None = None


class CandleQuery(BaseModel):
    symbol: str = Field(default="EURUSD")
    timeframe: str = Field(default="M15")
    limit: int = Field(default=250, ge=10, le=5000)


class TickSnapshot(BaseModel):
    symbol: str
    bid: float
    ask: float
    spread: float
    timestamp: datetime

