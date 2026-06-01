from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_services
from backend.app.db.session import get_db_session
from backend.app.models.signal import Signal
from backend.app.repositories.signal_repository import SignalRepository
from backend.app.schemas.analysis import AnalysisResponse, OpportunityResponse
from backend.app.services.analysis.indicators import compute_indicators
from backend.app.services.ai.feature_engineering import build_feature_dict
from backend.app.services.service_registry import ServiceRegistry
import pandas as pd
from fastapi.encoders import jsonable_encoder

router = APIRouter()


def _build_opportunity(
    *,
    symbol: str,
    timeframe: str,
    candles: list[dict],
    analysis: AnalysisResponse,
    prediction_label: str,
    prediction_probability: float,
    spread: float | None,
    quality_threshold: float,
) -> OpportunityResponse:
    entry = float(candles[-1]["close"]) if candles else 0.0
    atr = float(analysis.indicators.get("atr_14", 0.0))
    signal = analysis.composite_signal
    direction = 1 if signal == "buy" else -1
    stop = entry - direction * atr if atr > 0 else entry
    target = entry + direction * atr * 2 if atr > 0 else entry
    pattern = analysis.patterns[0].pattern if analysis.patterns else None
    rank_score = round((analysis.confidence * 0.55) + (prediction_probability * 0.45), 4)

    rejection_reason = None
    if not candles:
        rejection_reason = "No candle data"
    elif atr <= 0:
        rejection_reason = "ATR unavailable"
    elif signal == "hold":
        rejection_reason = "No directional signal"
    elif prediction_label != "approve":
        rejection_reason = "AI filter rejected"
    elif rank_score < quality_threshold:
        rejection_reason = f"Quality below {quality_threshold:.0%}"

    qualified = rejection_reason is None
    return OpportunityResponse(
        symbol=symbol,
        timeframe=timeframe,
        signal=signal,
        rank_score=rank_score,
        quality_threshold=quality_threshold,
        qualified=qualified,
        rejection_reason=rejection_reason,
        confidence=round(analysis.confidence, 4),
        ai_probability=round(prediction_probability, 4),
        ai_label=prediction_label,
        spread=spread,
        entry_price=round(entry, 5),
        stop_loss=round(stop, 5),
        take_profit=round(target, 5),
        trend=analysis.trend,
        pattern=pattern,
    )


@router.get("", response_model=AnalysisResponse)
async def analyze_market(
    symbol: str,
    timeframe: str,
    store_signal: bool = True,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> AnalysisResponse:
    candles = await services.market_data_engine.get_candles(symbol, timeframe, 300)
    analysis = services.analysis_engine.analyze(symbol, timeframe, candles)

    if store_signal and analysis.composite_signal != "hold":
        frame = pd.DataFrame(candles)
        indicators = compute_indicators(frame).dropna().reset_index(drop=True)
        features = build_feature_dict(indicators, analysis)
        signal = Signal(
            symbol=symbol,
            timeframe=timeframe,
            signal_type=analysis.composite_signal,
            classification=analysis.trend,
            pattern=analysis.patterns[0].pattern if analysis.patterns else None,
            confidence=analysis.confidence,
            probability=analysis.confidence,
            indicator_snapshot=jsonable_encoder(analysis.indicators),
            context={
                "support_levels": jsonable_encoder(analysis.support_levels),
                "resistance_levels": jsonable_encoder(analysis.resistance_levels),
                "patterns": jsonable_encoder([item.model_dump() for item in analysis.patterns]),
                "features": jsonable_encoder(features),
            },
        )
        await SignalRepository(session).create(signal)

    return analysis


@router.get("/scan", response_model=list[OpportunityResponse])
async def scan_opportunities(
    timeframe: str = "M15",
    limit: int = 12,
    services: ServiceRegistry = Depends(get_services),
) -> list[OpportunityResponse]:
    opportunities: list[OpportunityResponse] = []
    for symbol in services.market_data_engine.settings.default_symbols:
        candles = await services.market_data_engine.get_candles(symbol, timeframe, 300)
        if len(candles) < 60:
            continue
        analysis = services.analysis_engine.analyze(symbol, timeframe, candles)
        frame = pd.DataFrame(candles)
        indicators = compute_indicators(frame).dropna().reset_index(drop=True)
        if indicators.empty:
            continue
        features = build_feature_dict(indicators, analysis)
        prediction = services.trade_quality_model.predict(features)
        tick = await services.market_data_engine.latest_tick(symbol)
        opportunity = _build_opportunity(
            symbol=symbol,
            timeframe=timeframe,
            candles=candles,
            analysis=analysis,
            prediction_label=prediction.label,
            prediction_probability=prediction.probability,
            spread=tick["spread"] if tick else None,
            quality_threshold=services.market_data_engine.settings.min_signal_quality,
        )
        opportunities.append(opportunity)

    opportunities.sort(key=lambda item: (item.qualified, item.rank_score), reverse=True)
    return opportunities[:limit]
