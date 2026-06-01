from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import get_services
from backend.app.db.session import get_db_session
from backend.app.repositories.ai_repository import AIPredictionRepository
from backend.app.repositories.signal_repository import SignalRepository
from backend.app.repositories.trade_repository import TradeRepository
from backend.app.schemas.system import SystemSummaryResponse
from backend.app.services.service_registry import ServiceRegistry

router = APIRouter()


@router.get("/summary", response_model=SystemSummaryResponse)
async def get_system_summary(
    services: ServiceRegistry = Depends(get_services),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    account = await services.mt5_gateway.account_info()
    open_trades = await TradeRepository(session).list_open()
    latest_signals = await SignalRepository(session).latest(limit=10)
    latest_predictions = await AIPredictionRepository(session).latest(limit=10)
    return {
        "bot_status": "running" if not services.risk_manager.shutdown_triggered else "risk_shutdown",
        "connection": {
            "mt5_connected": services.mt5_gateway.connected,
            "paper_trading": services.trade_execution_engine.settings.paper_trading,
        },
        "account": account,
        "risk": {
            "daily_pnl": services.risk_manager.daily_pnl,
            "consecutive_losses": services.risk_manager.consecutive_losses,
            "shutdown_triggered": services.risk_manager.shutdown_triggered,
        },
        "open_trades": [trade.id for trade in open_trades],
        "latest_signals": [
            {
                "id": signal.id,
                "symbol": signal.symbol,
                "timeframe": signal.timeframe,
                "signal_type": signal.signal_type,
                "confidence": signal.confidence,
                "timestamp": signal.timestamp,
            }
            for signal in latest_signals
        ],
        "latest_predictions": [
            {
                "id": prediction.id,
                "label": prediction.label,
                "probability": prediction.probability,
                "confidence": prediction.confidence,
                "predicted_at": prediction.predicted_at,
            }
            for prediction in latest_predictions
        ],
    }


@router.post("/telegram-test")
async def send_telegram_test(
    services: ServiceRegistry = Depends(get_services),
) -> dict:
    delivered = await services.telegram_notifier.send("Sentinel FX test notification")
    return {"delivered": delivered, "detail": services.telegram_notifier.last_error}
