from fastapi import APIRouter, Depends, HTTPException

from backend.app.api.deps import get_services
from backend.app.schemas.market import CandleQuery, CandleResponse, TickSnapshot
from backend.app.services.service_registry import ServiceRegistry

router = APIRouter()


@router.get("/symbols", response_model=list[str])
async def get_symbols(services: ServiceRegistry = Depends(get_services)) -> list[str]:
    return services.market_data_engine.settings.default_symbols


@router.get("/candles", response_model=list[CandleResponse])
async def get_candles(
    query: CandleQuery = Depends(),
    services: ServiceRegistry = Depends(get_services),
) -> list[CandleResponse]:
    candles = await services.market_data_engine.get_candles(query.symbol, query.timeframe, query.limit)
    return [
        CandleResponse(
            id=f"{query.symbol}-{query.timeframe}-{index}",
            symbol=query.symbol,
            timeframe=query.timeframe,
            timestamp=candle["timestamp"],
            open=candle["open"],
            high=candle["high"],
            low=candle["low"],
            close=candle["close"],
            tick_volume=candle["tick_volume"],
            spread=candle.get("spread"),
            real_volume=candle.get("real_volume"),
        )
        for index, candle in enumerate(candles)
    ]


@router.get("/tick", response_model=TickSnapshot)
async def get_tick(symbol: str, services: ServiceRegistry = Depends(get_services)) -> TickSnapshot:
    tick = await services.market_data_engine.latest_tick(symbol)
    if not tick:
        raise HTTPException(status_code=404, detail="Tick data unavailable")
    return TickSnapshot(**tick)
