from datetime import datetime

from pydantic import BaseModel

from backend.app.schemas.common import OrmBaseModel


class PredictionRequest(BaseModel):
    symbol: str
    timeframe: str
    features: dict


class PredictionResponse(BaseModel):
    label: str
    score: float
    probability: float
    confidence: float
    model_name: str
    timestamp: datetime


class TrainingSample(BaseModel):
    features: dict[str, float]
    label: int


class AIPredictionResponse(OrmBaseModel):
    id: str
    signal_id: str | None = None
    trade_id: str | None = None
    model_name: str
    score: float
    probability: float
    confidence: float
    label: str
    features: dict
    predicted_at: datetime
