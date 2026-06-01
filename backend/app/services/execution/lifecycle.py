from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger
from backend.app.models.trade import Trade
from backend.app.repositories.trade_repository import TradeRepository
from backend.app.services.ai.model_service import TradeQualityModelService
from backend.app.services.integration.telegram import TelegramNotifier
from backend.app.services.market.data_engine import MarketDataEngine
from backend.app.services.market.mt5_client import MT5Gateway
from backend.app.services.risk.manager import RiskManager


logger = get_logger(__name__)


class TradeLifecycleManager:
    def __init__(
        self,
        settings: Settings,
        gateway: MT5Gateway,
        market_data_engine: MarketDataEngine,
        risk_manager: RiskManager,
        trade_quality_model: TradeQualityModelService,
        telegram_notifier: TelegramNotifier,
        session_factory: async_sessionmaker[AsyncSession],
        poll_interval_seconds: float = 2.0,
    ) -> None:
        self.settings = settings
        self.gateway = gateway
        self.market_data_engine = market_data_engine
        self.risk_manager = risk_manager
        self.trade_quality_model = trade_quality_model
        self.telegram_notifier = telegram_notifier
        self.session_factory = session_factory
        self.poll_interval_seconds = poll_interval_seconds
        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run(), name="trade-lifecycle-manager")

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                await self.sync_once()
            except Exception:  # pragma: no cover
                logger.exception("Trade lifecycle sync failed")
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self.poll_interval_seconds)
            except asyncio.TimeoutError:
                continue

    async def sync_once(self) -> dict[str, int]:
        stats = {"synced": 0, "updated": 0, "closed": 0, "partial": 0}
        async with self.session_factory() as session:
            repository = TradeRepository(session)
            open_trades = await repository.list_open()
            if not open_trades:
                return stats

            account = await self.gateway.account_info()
            account_balance = float(account["balance"])

            for trade in open_trades:
                changed, closed, partial = await self._sync_trade(session, repository, trade, account_balance)
                stats["synced"] += 1
                if changed:
                    stats["updated"] += 1
                if closed:
                    stats["closed"] += 1
                if partial:
                    stats["partial"] += 1

        return stats

    async def close_trade(
        self,
        session: AsyncSession,
        trade: Trade,
        *,
        volume: float | None = None,
        reason: str = "manual_close",
    ) -> Trade:
        if trade.status not in {"open", "partial"}:
            raise ValueError("Trade is not open")

        close_volume = round(min(volume or trade.quantity, trade.quantity), 2)
        if close_volume <= 0:
            raise ValueError("Close volume must be positive")

        account = await self.gateway.account_info()
        account_balance = float(account["balance"])
        repository = TradeRepository(session)

        if trade.mode == "live":
            if not trade.broker_ticket:
                raise ValueError("Live trade has no broker ticket")
            result = await self.gateway.close_position(
                ticket=trade.broker_ticket,
                symbol=trade.symbol,
                side=trade.side,
                volume=close_volume,
                deviation=int(self.settings.slippage_pips * 10),
                comment=f"{self.settings.app_name}:{reason}",
            )
            if not result["success"]:
                raise ValueError(f"Broker close failed: {result.get('error') or result.get('comment')}")
            return await self._apply_fill(
                repository,
                trade,
                exit_price=float(result["price"]),
                closed_volume=close_volume,
                account_balance=account_balance,
                reason=reason,
            )

        tick = await self.market_data_engine.latest_tick(trade.symbol)
        if tick is None:
            raise ValueError("No tick data available for manual close")
        return await self._apply_fill(
            repository,
            trade,
            exit_price=self._market_exit_price(trade.side, tick),
            closed_volume=close_volume,
            account_balance=account_balance,
            reason=reason,
        )

    async def _sync_trade(
        self,
        session: AsyncSession,
        repository: TradeRepository,
        trade: Trade,
        account_balance: float,
    ) -> tuple[bool, bool, bool]:
        if trade.mode == "live":
            return await self._sync_live_trade(repository, trade, account_balance)
        return await self._sync_paper_trade(repository, trade, account_balance)

    async def _sync_paper_trade(
        self,
        repository: TradeRepository,
        trade: Trade,
        account_balance: float,
    ) -> tuple[bool, bool, bool]:
        tick = await self.market_data_engine.latest_tick(trade.symbol)
        if tick is None:
            return False, False, False

        changed = False
        partial = False
        market_price = self._market_exit_price(trade.side, tick)

        if self._apply_trailing_stop(trade, market_price):
            changed = True

        if self._partial_target_hit(trade, market_price):
            updated_trade = await self._apply_fill(
                repository,
                trade,
                exit_price=trade.partial_take_profit or market_price,
                closed_volume=self._partial_close_volume(trade),
                account_balance=account_balance,
                reason="partial_take_profit",
            )
            partial = updated_trade.status == "partial"
            changed = True
            if updated_trade.status == "closed":
                return True, True, partial

        if self._stop_hit(trade, market_price):
            await self._close_trade_record(
                repository,
                trade,
                exit_price=trade.stop_loss,
                total_pnl=await self._full_trade_pnl(trade, trade.stop_loss),
                account_balance=account_balance,
                reason="stop_loss",
            )
            return True, True, partial

        if self._take_profit_hit(trade, market_price):
            await self._close_trade_record(
                repository,
                trade,
                exit_price=trade.take_profit,
                total_pnl=await self._full_trade_pnl(trade, trade.take_profit),
                account_balance=account_balance,
                reason="take_profit",
            )
            return True, True, partial

        if changed:
            await repository.update(trade)
        return changed, False, partial

    async def _sync_live_trade(
        self,
        repository: TradeRepository,
        trade: Trade,
        account_balance: float,
    ) -> tuple[bool, bool, bool]:
        if not trade.broker_ticket:
            logger.warning("Live trade %s has no broker ticket", trade.id)
            return False, False, False

        position = await self.gateway.get_position(trade.broker_ticket)
        history = await self.gateway.get_deal_history(position_ticket=trade.broker_ticket)
        history_total = self._history_total_pnl(history)
        recorded_realized = float(self._metadata(trade).get("realized_pnl", 0.0))
        changed = False
        partial = False

        if position:
            tick = await self.market_data_engine.latest_tick(trade.symbol)
            market_price = self._market_exit_price(trade.side, tick) if tick else float(position["price_current"])

            if self._apply_trailing_stop(trade, market_price):
                result = await self.gateway.modify_position(
                    ticket=trade.broker_ticket,
                    symbol=trade.symbol,
                    stop_loss=trade.stop_loss,
                    take_profit=trade.take_profit,
                )
                if result["success"]:
                    changed = True
                else:
                    logger.warning("Failed to modify broker position %s: %s", trade.broker_ticket, result)

            broker_volume = round(float(position["volume"]), 2)
            if broker_volume < round(trade.quantity, 2):
                delta_realized = history_total - recorded_realized
                if abs(delta_realized) > 1e-6:
                    self._register_realized_pnl(trade, delta_realized, account_balance)
                trade.quantity = broker_volume
                trade.status = "partial"
                partial = True
                changed = True

            if self._partial_target_hit(trade, market_price):
                result = await self.gateway.close_position(
                    ticket=trade.broker_ticket,
                    symbol=trade.symbol,
                    side=trade.side,
                    volume=self._partial_close_volume(trade),
                    deviation=int(self.settings.slippage_pips * 10),
                    comment=f"{self.settings.app_name}:partial_take_profit",
                )
                if result["success"]:
                    updated_trade = await self._apply_fill(
                        repository,
                        trade,
                        exit_price=float(result["price"]),
                        closed_volume=self._partial_close_volume(trade),
                        account_balance=account_balance,
                        reason="partial_take_profit",
                    )
                    partial = updated_trade.status == "partial"
                    changed = True
                    if updated_trade.status == "closed":
                        return True, True, partial
                else:
                    logger.warning("Failed to execute partial close for %s: %s", trade.id, result)

            if changed:
                await repository.update(trade)
            return changed, False, partial

        if history:
            total_pnl = history_total
            exit_price = self._history_exit_price(history) or trade.entry_price
            await self._close_trade_record(
                repository,
                trade,
                exit_price=exit_price,
                total_pnl=total_pnl,
                account_balance=account_balance,
                reason="broker_sync_close",
            )
            return True, True, partial

        return False, False, False

    def _metadata(self, trade: Trade) -> dict[str, Any]:
        metadata = dict(trade.metadata_json or {})
        metadata.setdefault("initial_quantity", trade.quantity)
        metadata.setdefault("realized_pnl", 0.0)
        metadata.setdefault("partial_tp_done", False)
        metadata.setdefault("close_events", [])
        return metadata

    def _direction(self, side: str) -> int:
        return 1 if side == "buy" else -1

    def _market_exit_price(self, side: str, tick: dict[str, Any]) -> float:
        return float(tick["bid"]) if side == "buy" else float(tick["ask"])

    async def _contract_size(self, symbol: str) -> float:
        details = await self.gateway.symbol_details(symbol)
        return float(details["contract_size"])

    async def _trade_pnl(self, trade: Trade, exit_price: float, volume: float) -> float:
        contract_size = await self._contract_size(trade.symbol)
        direction = self._direction(trade.side)
        pnl = (exit_price - trade.entry_price) * direction * contract_size * volume
        return round(pnl, 2)

    async def _full_trade_pnl(self, trade: Trade, exit_price: float) -> float:
        metadata = self._metadata(trade)
        realized = float(metadata.get("realized_pnl", 0.0))
        remaining = await self._trade_pnl(trade, exit_price, trade.quantity)
        return round(realized + remaining, 2)

    def _partial_close_volume(self, trade: Trade) -> float:
        return round(max(trade.quantity / 2, 0.01), 2)

    def _partial_target_hit(self, trade: Trade, market_price: float) -> bool:
        metadata = self._metadata(trade)
        if metadata.get("partial_tp_done"):
            return False
        if trade.partial_take_profit is None:
            return False
        if trade.side == "buy":
            return market_price >= trade.partial_take_profit
        return market_price <= trade.partial_take_profit

    def _stop_hit(self, trade: Trade, market_price: float) -> bool:
        if trade.side == "buy":
            return market_price <= trade.stop_loss
        return market_price >= trade.stop_loss

    def _take_profit_hit(self, trade: Trade, market_price: float) -> bool:
        if trade.side == "buy":
            return market_price >= trade.take_profit
        return market_price <= trade.take_profit

    def _apply_trailing_stop(self, trade: Trade, market_price: float) -> bool:
        if trade.trailing_stop is None or trade.trailing_stop <= 0:
            return False
        if trade.side == "buy":
            candidate = round(market_price - trade.trailing_stop, 5)
            if candidate > trade.stop_loss and market_price > trade.entry_price:
                trade.stop_loss = candidate
                return True
            return False
        candidate = round(market_price + trade.trailing_stop, 5)
        if candidate < trade.stop_loss and market_price < trade.entry_price:
            trade.stop_loss = candidate
            return True
        return False

    def _register_realized_pnl(self, trade: Trade, pnl: float, account_balance: float) -> None:
        metadata = self._metadata(trade)
        metadata["realized_pnl"] = round(float(metadata.get("realized_pnl", 0.0)) + pnl, 2)
        trade.metadata_json = metadata
        self.risk_manager.register_trade_outcome(trade.symbol, pnl, account_balance)

    def _append_close_event(self, trade: Trade, reason: str, volume: float, price: float, pnl: float) -> None:
        metadata = self._metadata(trade)
        events = list(metadata.get("close_events", []))
        events.append(
            {
                "reason": reason,
                "volume": volume,
                "price": round(price, 5),
                "pnl": round(pnl, 2),
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )
        metadata["close_events"] = events
        trade.metadata_json = metadata

    async def _apply_fill(
        self,
        repository: TradeRepository,
        trade: Trade,
        *,
        exit_price: float,
        closed_volume: float,
        account_balance: float,
        reason: str,
    ) -> Trade:
        pnl = await self._trade_pnl(trade, exit_price, closed_volume)
        self._append_close_event(trade, reason, closed_volume, exit_price, pnl)
        self._register_realized_pnl(trade, pnl, account_balance)

        remaining = round(trade.quantity - closed_volume, 2)
        metadata = self._metadata(trade)
        if reason == "partial_take_profit":
            metadata["partial_tp_done"] = True
        trade.metadata_json = metadata

        if remaining > 0.0:
            trade.quantity = remaining
            trade.status = "partial"
            trade.notes = f"{reason} executed for {closed_volume:.2f} lots"
            await repository.update(trade)
            await self.telegram_notifier.send(
                f"{trade.mode.upper()} partial close {trade.symbol} {trade.side} volume={closed_volume:.2f} "
                f"price={exit_price:.5f} pnl={pnl:.2f}"
            )
            return trade

        total_pnl = float(self._metadata(trade).get("realized_pnl", pnl))
        return await self._close_trade_record(
            repository,
            trade,
            exit_price=exit_price,
            total_pnl=total_pnl,
            account_balance=account_balance,
            reason=reason,
        )

    async def _close_trade_record(
        self,
        repository: TradeRepository,
        trade: Trade,
        *,
        exit_price: float,
        total_pnl: float,
        account_balance: float,
        reason: str,
    ) -> Trade:
        metadata = self._metadata(trade)
        recorded = float(metadata.get("realized_pnl", 0.0))
        delta = round(total_pnl - recorded, 2)
        if abs(delta) > 1e-6:
            self._register_realized_pnl(trade, delta, account_balance)
            metadata = self._metadata(trade)

        metadata["realized_pnl"] = round(total_pnl, 2)
        trade.metadata_json = metadata
        trade.quantity = 0.0
        trade.exit_price = round(exit_price, 5)
        trade.pnl = round(total_pnl, 2)
        trade.status = "closed"
        trade.closed_at = datetime.now(UTC)
        trade.notes = reason
        await repository.update(trade)
        await self._train_from_trade(trade)
        await self.telegram_notifier.send(
            f"{trade.mode.upper()} close {trade.symbol} {trade.side} price={trade.exit_price:.5f} "
            f"pnl={trade.pnl:.2f} reason={reason}"
        )
        return trade

    async def _train_from_trade(self, trade: Trade) -> None:
        features = self._metadata(trade).get("ai_features")
        if not isinstance(features, dict) or trade.pnl is None:
            return
        label = 1 if trade.pnl > 0 else 0
        self.trade_quality_model.partial_fit([features], [label])

    def _history_total_pnl(self, history: list[dict[str, Any]]) -> float:
        return round(
            sum(
                float(item.get("profit", 0.0))
                + float(item.get("commission", 0.0))
                + float(item.get("swap", 0.0))
                - float(item.get("fee", 0.0))
                for item in history
                if float(item.get("volume", 0.0)) > 0
            ),
            2,
        )

    def _history_exit_price(self, history: list[dict[str, Any]]) -> float | None:
        priced = [item for item in history if float(item.get("price", 0.0)) > 0]
        if not priced:
            return None
        priced.sort(key=lambda item: item["time"])
        return round(float(priced[-1]["price"]), 5)
