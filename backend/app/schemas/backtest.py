from pydantic import BaseModel, Field


class BacktestRequest(BaseModel):
    symbol: str
    timeframe: str
    initial_balance: float = Field(default=10_000.0, gt=0)
    risk_pct: float = Field(default=1.0, gt=0, le=5)
    limit: int = Field(default=1500, ge=100, le=10000)


class BacktestResult(BaseModel):
    trades: int
    win_rate: float
    profit_factor: float
    total_return_pct: float
    max_drawdown_pct: float
    average_r_multiple: float
    equity_curve: list[float]

