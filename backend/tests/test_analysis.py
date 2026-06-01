import pandas as pd

from backend.app.services.analysis.analysis_engine import AnalysisEngine
from backend.app.services.analysis.indicators import compute_indicators


def test_compute_indicators_creates_expected_columns(sample_candles):
    frame = pd.DataFrame(sample_candles)
    indicators = compute_indicators(frame)
    assert {"rsi_14", "macd", "ema_20", "ema_50", "atr_14", "bb_upper"}.issubset(indicators.columns)


def test_analysis_engine_returns_actionable_payload(sample_candles):
    engine = AnalysisEngine()
    result = engine.analyze("EURUSD", "M15", sample_candles)
    assert result.symbol == "EURUSD"
    assert result.timeframe == "M15"
    assert result.composite_signal in {"buy", "sell", "hold"}
    assert 0.0 <= result.confidence <= 0.95

