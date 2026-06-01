from datetime import datetime

from pydantic import BaseModel

from backend.app.schemas.common import OrmBaseModel


class PatternSignal(BaseModel):
    pattern: str
    classification: str
    confidence: float
    probability: float
    timestamp: datetime


class AnalysisResponse(BaseModel):
    symbol: str
    timeframe: str
    trend: str
    support_levels: list[float]
    resistance_levels: list[float]
    indicators: dict
    patterns: list[PatternSignal]
    composite_signal: str
    confidence: float


class OpportunityResponse(BaseModel):
    symbol: str
    timeframe: str
    signal: str
    rank_score: float
    quality_threshold: float
    qualified: bool
    rejection_reason: str | None = None
    confidence: float
    ai_probability: float
    ai_label: str
    spread: float | None = None
    entry_price: float
    stop_loss: float
    take_profit: float
    trend: str
    pattern: str | None = None


class SignalResponse(OrmBaseModel):
    id: str
    symbol: str
    timeframe: str
    signal_type: str
    classification: str
    pattern: str | None = None
    confidence: float
    probability: float
    indicator_snapshot: dict
    context: dict
    timestamp: datetime
