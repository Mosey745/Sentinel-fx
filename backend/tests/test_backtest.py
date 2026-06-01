from backend.app.core.config import Settings
from backend.app.services.ai.model_service import TradeQualityModelService
from backend.app.services.analysis.analysis_engine import AnalysisEngine
from backend.app.services.backtest.engine import BacktestEngine


def test_backtest_engine_returns_metrics(sample_candles):
    settings = Settings(
        SECRET_KEY="secret",
        ENCRYPTION_KEY="MDEyMzQ1Njc4OUFCQ0RFRjAxMjM0NTY3ODlBQkNERUY=",
    )
    engine = BacktestEngine(
        analysis_engine=AnalysisEngine(),
        trade_quality_model=TradeQualityModelService(settings),
    )
    result = engine.run(
        symbol="EURUSD",
        timeframe="M15",
        candles=sample_candles,
        initial_balance=10_000,
        risk_pct=1.0,
    )
    assert result.trades >= 0
    assert len(result.equity_curve) > 0
