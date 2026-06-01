from fastapi import APIRouter, Depends

from backend.app.api.routes import ai, analysis, backtest, health, market, settings, system, trading
from backend.app.core.auth import require_operator_api_key

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router, tags=["health"])
protected = [Depends(require_operator_api_key)]
api_router.include_router(system.router, prefix="/system", tags=["system"], dependencies=protected)
api_router.include_router(market.router, prefix="/market", tags=["market"], dependencies=protected)
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"], dependencies=protected)
api_router.include_router(ai.router, prefix="/ai", tags=["ai"], dependencies=protected)
api_router.include_router(trading.router, prefix="/trades", tags=["trades"], dependencies=protected)
api_router.include_router(backtest.router, prefix="/backtest", tags=["backtest"], dependencies=protected)
api_router.include_router(settings.router, prefix="/settings", tags=["settings"], dependencies=protected)
