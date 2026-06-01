import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_services
from backend.app.api.routes.analysis import scan_opportunities
from backend.app.db.session import get_db_session
from backend.app.repositories.trade_repository import TradeRepository
from backend.app.schemas.trading import (
    BrokerPositionResponse,
    TradeCloseRequest,
    TradeCreateRequest,
    TradeResponse,
    TradeSyncResponse,
    TradeUpdateRequest,
)
from backend.app.services.analysis.indicators import compute_indicators
from backend.app.services.ai.feature_engineering import build_feature_dict
from backend.app.services.service_registry import ServiceRegistry

router = APIRouter()


@router.get("", response_model=list[TradeResponse])
async def list_trades(session: AsyncSession = Depends(get_db_session)) -> list[TradeResponse]:
    trades = await TradeRepository(session).latest()
    return [TradeResponse.model_validate(trade) for trade in trades]


@router.post("", response_model=TradeResponse)
async def create_trade(
    payload: TradeCreateRequest,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> TradeResponse:
    candles = await services.market_data_engine.get_candles(payload.symbol, payload.timeframe, 300)
    analysis = services.analysis_engine.analyze(payload.symbol, payload.timeframe, candles)
    frame = pd.DataFrame(candles)
    indicators = compute_indicators(frame).dropna().reset_index(drop=True)
    features = build_feature_dict(indicators, analysis)
    prediction = services.trade_quality_model.predict(features)
    payload = payload.model_copy(
        update={
            "metadata_json": {
                **payload.metadata_json,
                "ai_features": features,
                "ai_model": prediction.model_name,
                "analysis_signal": analysis.composite_signal,
            }
        }
    )

    if prediction.label != "approve":
        raise HTTPException(status_code=422, detail="AI filter rejected the trade")

    trade = await services.trade_execution_engine.execute_trade(session, payload, prediction)
    return TradeResponse.model_validate(trade)


@router.post("/auto", response_model=TradeResponse)
async def auto_trade(
    symbol: str,
    timeframe: str,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> TradeResponse:
    candles = await services.market_data_engine.get_candles(symbol, timeframe, 300)
    analysis = services.analysis_engine.analyze(symbol, timeframe, candles)
    if analysis.composite_signal == "hold":
        raise HTTPException(status_code=422, detail="No actionable trade signal")

    entry = candles[-1]["close"]
    atr = analysis.indicators["atr_14"]
    direction = 1 if analysis.composite_signal == "buy" else -1
    stop = entry - direction * atr
    target = entry + direction * atr * 2

    payload = TradeCreateRequest(
        symbol=symbol,
        timeframe=timeframe,
        side=analysis.composite_signal,
        entry_price=entry,
        stop_loss=stop,
        take_profit=target,
        strategy="ai_multi_factor",
    )
    return await create_trade(payload, services, session)


@router.post("/auto-best", response_model=TradeResponse)
async def auto_best_trade(
    timeframe: str = "M15",
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> TradeResponse:
    opportunities = await scan_opportunities(timeframe=timeframe, limit=1, services=services)
    if not opportunities:
        raise HTTPException(status_code=422, detail="No AI-approved opportunity found across the watchlist")

    best = opportunities[0]
    payload = TradeCreateRequest(
        symbol=best.symbol,
        timeframe=best.timeframe,
        side=best.signal,
        entry_price=best.entry_price,
        stop_loss=best.stop_loss,
        take_profit=best.take_profit,
        strategy="ai_watchlist_best",
        metadata_json={"rank_score": best.rank_score, "ai_probability": best.ai_probability},
    )
    return await create_trade(payload, services, session)


@router.get("/broker/positions", response_model=list[BrokerPositionResponse])
async def broker_positions(
    symbol: str | None = None,
    services: ServiceRegistry = Depends(get_services),
) -> list[BrokerPositionResponse]:
    positions = await services.mt5_gateway.get_positions(symbol=symbol)
    return [BrokerPositionResponse.model_validate(position) for position in positions]


@router.post("/sync", response_model=TradeSyncResponse)
async def sync_trades(services: ServiceRegistry = Depends(get_services)) -> TradeSyncResponse:
    stats = await services.trade_lifecycle_manager.sync_once()
    return TradeSyncResponse(**stats)


@router.patch("/{trade_id}", response_model=TradeResponse)
async def update_trade(
    trade_id: str,
    payload: TradeUpdateRequest,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> TradeResponse:
    repository = TradeRepository(session)
    trade = await repository.get(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")

    if payload.stop_loss is not None:
        trade.stop_loss = payload.stop_loss
    if payload.take_profit is not None:
        trade.take_profit = payload.take_profit
    if payload.trailing_stop is not None:
        trade.trailing_stop = payload.trailing_stop
    if payload.partial_take_profit is not None:
        trade.partial_take_profit = payload.partial_take_profit
    if payload.notes is not None:
        trade.notes = payload.notes

    if trade.mode == "live" and trade.broker_ticket and trade.status in {"open", "partial"}:
        result = await services.mt5_gateway.modify_position(
            ticket=trade.broker_ticket,
            symbol=trade.symbol,
            stop_loss=trade.stop_loss,
            take_profit=trade.take_profit,
        )
        if not result["success"]:
            raise HTTPException(status_code=422, detail=f"Broker update failed: {result.get('comment')}")

    trade = await repository.update(trade)
    return TradeResponse.model_validate(trade)


@router.post("/{trade_id}/close", response_model=TradeResponse)
async def close_trade(
    trade_id: str,
    payload: TradeCloseRequest,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> TradeResponse:
    repository = TradeRepository(session)
    trade = await repository.get(trade_id)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found")

    try:
        trade = await services.trade_lifecycle_manager.close_trade(
            session,
            trade,
            volume=payload.volume,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return TradeResponse.model_validate(trade)
