"""SQLAlchemy model registry."""

from backend.app.models.ai_prediction import AIPrediction
from backend.app.models.market_data import MarketCandle
from backend.app.models.performance_metric import PerformanceMetric
from backend.app.models.signal import Signal
from backend.app.models.trade import Trade
from backend.app.models.user_setting import UserSetting

__all__ = [
    "AIPrediction",
    "MarketCandle",
    "PerformanceMetric",
    "Signal",
    "Trade",
    "UserSetting",
]
