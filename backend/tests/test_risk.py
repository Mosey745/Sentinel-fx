from backend.app.core.config import Settings
from backend.app.services.risk.manager import RiskManager


def test_risk_manager_calculates_position_and_approves_trade():
    settings = Settings(
        SECRET_KEY="secret",
        ENCRYPTION_KEY="MDEyMzQ1Njc4OUFCQ0RFRjAxMjM0NTY3ODlBQkNERUY=",
    )
    manager = RiskManager(settings=settings)
    decision = manager.evaluate_trade(
        symbol="EURUSD",
        balance=10_000,
        equity=10_000,
        open_trades=0,
        side="buy",
        entry=1.1000,
        stop=1.0980,
        spread=0.0001,
        risk_pct=1.0,
    )
    assert decision.approved is True
    assert decision.size > 0
    assert decision.risk_amount == 100.0
