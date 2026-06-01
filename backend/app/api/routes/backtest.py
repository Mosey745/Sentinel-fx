from fastapi import APIRouter, Depends

from backend.app.api.deps import get_services
from backend.app.schemas.backtest import BacktestRequest, BacktestResult
from backend.app.services.service_registry import ServiceRegistry

router = APIRouter()


@router.post("", response_model=BacktestResult)
async def run_backtest(
    payload: BacktestRequest,
    services: ServiceRegistry = Depends(get_services),
) -> BacktestResult:
    candles = await services.market_data_engine.get_candles(payload.symbol, payload.timeframe, payload.limit)
    return services.backtest_engine.run(
        symbol=payload.symbol,
        timeframe=payload.timeframe,
        candles=candles,
        initial_balance=payload.initial_balance,
        risk_pct=payload.risk_pct,
    )

