from dataclasses import dataclass

from backend.app.services.ai.model_service import TradeQualityModelService
from backend.app.services.analysis.analysis_engine import AnalysisEngine
from backend.app.services.backtest.engine import BacktestEngine
from backend.app.services.execution.engine import TradeExecutionEngine
from backend.app.services.execution.lifecycle import TradeLifecycleManager
from backend.app.services.integration.telegram import TelegramNotifier
from backend.app.services.market.data_engine import MarketDataEngine
from backend.app.services.market.mt5_client import MT5Gateway
from backend.app.services.risk.manager import RiskManager
from backend.app.utils.websocket_manager import WebSocketManager


@dataclass(slots=True)
class ServiceRegistry:
    mt5_gateway: MT5Gateway
    market_data_engine: MarketDataEngine
    analysis_engine: AnalysisEngine
    trade_quality_model: TradeQualityModelService
    risk_manager: RiskManager
    trade_execution_engine: TradeExecutionEngine
    trade_lifecycle_manager: TradeLifecycleManager
    telegram_notifier: TelegramNotifier
    backtest_engine: BacktestEngine
    websocket_manager: WebSocketManager
