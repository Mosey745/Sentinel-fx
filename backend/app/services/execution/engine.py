from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import Settings
from backend.app.models.trade import Trade
from backend.app.repositories.trade_repository import TradeRepository
from backend.app.schemas.ai import PredictionResponse
from backend.app.schemas.trading import TradeCreateRequest
from backend.app.services.integration.telegram import TelegramNotifier
from backend.app.services.market.mt5_client import MT5Gateway
from backend.app.services.risk.manager import RiskManager


class TradeExecutionEngine:
    def __init__(
        self,
        settings: Settings,
        gateway: MT5Gateway,
        risk_manager: RiskManager,
        telegram_notifier: TelegramNotifier,
    ) -> None:
        self.settings = settings
        self.gateway = gateway
        self.risk_manager = risk_manager
        self.telegram_notifier = telegram_notifier
        self.paper_balance = 10_000.0

    async def execute_trade(
        self,
        session: AsyncSession,
        request: TradeCreateRequest,
        ai_prediction: PredictionResponse | None = None,
        source_signal_id: str | None = None,
    ) -> Trade:
        trade_repo = TradeRepository(session)
        account = await self.gateway.account_info()
        open_trades = await trade_repo.list_open()
        tick = await self.gateway.get_tick(request.symbol)
        spread = tick["spread"] if tick else 0.0
        metadata_json = dict(request.metadata_json)

        decision = self.risk_manager.evaluate_trade(
            symbol=request.symbol,
            balance=account["balance"],
            equity=account["equity"],
            open_trades=len(open_trades),
            side=request.side,
            entry=request.entry_price,
            stop=request.stop_loss,
            spread=spread,
            risk_pct=request.risk_pct,
        )
        if not decision.approved:
            raise ValueError(decision.reason)

        trade = Trade(
            symbol=request.symbol,
            timeframe=request.timeframe,
            side=request.side,
            status="open",
            mode="paper" if self.settings.paper_trading else "live",
            quantity=decision.size,
            entry_price=request.entry_price,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit,
            partial_take_profit=request.partial_take_profit,
            spread=spread,
            strategy=request.strategy,
            ai_confidence=ai_prediction.confidence if ai_prediction else None,
            source_signal_id=source_signal_id,
            metadata_json={
                **metadata_json,
                "initial_quantity": decision.size,
                "realized_pnl": float(metadata_json.get("realized_pnl", 0.0)),
                "partial_tp_done": bool(metadata_json.get("partial_tp_done", False)),
            },
            opened_at=datetime.now(UTC),
        )

        if self.settings.paper_trading:
            trade.notes = "Paper trade executed locally"
        else:
            result = await self.gateway.place_order(
                symbol=request.symbol,
                side=request.side,
                volume=decision.size,
                stop_loss=request.stop_loss,
                take_profit=request.take_profit,
                deviation=int(self.settings.slippage_pips * 10),
                comment=f"{self.settings.app_name}:{request.strategy}",
            )
            if not result["success"]:
                raise ValueError(f"Live execution failed: {result['error']}")
            trade.broker_ticket = result["ticket"]
            trade.entry_price = result["price"]
            trade.notes = result.get("comment")

        trade = await trade_repo.create(trade)
        await self.telegram_notifier.send(
            f"{trade.mode.upper()} {trade.side.upper()} {trade.symbol} size={trade.quantity} "
            f"entry={trade.entry_price:.5f} sl={trade.stop_loss:.5f} tp={trade.take_profit:.5f}"
        )
        return trade
