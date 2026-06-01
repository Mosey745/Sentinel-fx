import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_services
from backend.app.db.session import get_db_session
from backend.app.models.ai_prediction import AIPrediction
from backend.app.repositories.ai_repository import AIPredictionRepository
from backend.app.schemas.ai import PredictionResponse, TrainingSample
from backend.app.services.analysis.indicators import compute_indicators
from backend.app.services.ai.feature_engineering import build_feature_dict
from backend.app.services.service_registry import ServiceRegistry

router = APIRouter()


@router.get("/predict", response_model=PredictionResponse)
async def predict_trade_quality(
    symbol: str,
    timeframe: str,
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> PredictionResponse:
    candles = await services.market_data_engine.get_candles(symbol, timeframe, 300)
    analysis = services.analysis_engine.analyze(symbol, timeframe, candles)
    frame = pd.DataFrame(candles)
    indicators = compute_indicators(frame).dropna().reset_index(drop=True)
    features = build_feature_dict(indicators, analysis)
    prediction = services.trade_quality_model.predict(features)

    await AIPredictionRepository(session).create(
        AIPrediction(
            model_name=prediction.model_name,
            score=prediction.score,
            probability=prediction.probability,
            confidence=prediction.confidence,
            label=prediction.label,
            features=features,
        )
    )
    return prediction


@router.post("/train")
async def train_model(
    samples: list[TrainingSample],
    services: ServiceRegistry = Depends(get_services),
) -> dict:
    services.trade_quality_model.partial_fit(
        [sample.features for sample in samples],
        [sample.label for sample in samples],
    )
    return {"status": "trained", "samples": len(samples)}
