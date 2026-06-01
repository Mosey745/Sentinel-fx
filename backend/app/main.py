from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.router import api_router
from backend.app.core.auth import websocket_operator_api_key_allowed
from backend.app.core.config import get_settings
from backend.app.core.logging import configure_logging, get_logger
from backend.app.core.rate_limit import RateLimitMiddleware
from backend.app.db.init_db import create_database
from backend.app.db.session import SessionLocal, engine
from backend.app.services.ai.model_service import TradeQualityModelService
from backend.app.services.analysis.analysis_engine import AnalysisEngine
from backend.app.services.backtest.engine import BacktestEngine
from backend.app.services.execution.engine import TradeExecutionEngine
from backend.app.services.execution.lifecycle import TradeLifecycleManager
from backend.app.services.integration.telegram import TelegramNotifier
from backend.app.services.market.data_engine import MarketDataEngine
from backend.app.services.market.mt5_client import MT5Gateway
from backend.app.services.risk.manager import RiskManager
from backend.app.services.service_registry import ServiceRegistry
from backend.app.utils.websocket_manager import WebSocketManager

settings = get_settings()
configure_logging(settings)
logger = get_logger(__name__)

DEV_ORIGIN_REGEX = (
    r"^https?://("
    r"localhost|127\.0\.0\.1|"
    r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
    r"172\.(1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3}|"
    r"192\.168\.\d{1,3}\.\d{1,3}"
    r")(:\d+)?$"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_database(engine)

    websocket_manager = WebSocketManager()
    mt5_gateway = MT5Gateway(settings)
    analysis_engine = AnalysisEngine()
    trade_quality_model = TradeQualityModelService(settings)
    telegram_notifier = TelegramNotifier(settings)
    risk_manager = RiskManager(settings=settings)
    market_data_engine = MarketDataEngine(settings, mt5_gateway, websocket_manager)
    trade_execution_engine = TradeExecutionEngine(settings, mt5_gateway, risk_manager, telegram_notifier)
    trade_lifecycle_manager = TradeLifecycleManager(
        settings=settings,
        gateway=mt5_gateway,
        market_data_engine=market_data_engine,
        risk_manager=risk_manager,
        trade_quality_model=trade_quality_model,
        telegram_notifier=telegram_notifier,
        session_factory=SessionLocal,
    )
    backtest_engine = BacktestEngine(analysis_engine=analysis_engine, trade_quality_model=trade_quality_model)

    app.state.services = ServiceRegistry(
        mt5_gateway=mt5_gateway,
        market_data_engine=market_data_engine,
        analysis_engine=analysis_engine,
        trade_quality_model=trade_quality_model,
        risk_manager=risk_manager,
        trade_execution_engine=trade_execution_engine,
        trade_lifecycle_manager=trade_lifecycle_manager,
        telegram_notifier=telegram_notifier,
        backtest_engine=backtest_engine,
        websocket_manager=websocket_manager,
    )

    await mt5_gateway.connect()
    await market_data_engine.start()
    await trade_lifecycle_manager.start()
    logger.info("Sentinel FX started")
    try:
        yield
    finally:
        await trade_lifecycle_manager.stop()
        await market_data_engine.stop()
        await mt5_gateway.shutdown()
        logger.info("Sentinel FX stopped")


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_origin_regex=DEV_ORIGIN_REGEX if settings.app_env == "development" else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.include_router(api_router)


@app.websocket("/ws/{channel}")
async def websocket_stream(websocket: WebSocket, channel: str) -> None:
    if not await websocket_operator_api_key_allowed(websocket):
        return
    manager = websocket.app.state.services.websocket_manager
    await manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(channel, websocket)
