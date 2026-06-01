from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger
from backend.app.utils.timeframes import MT5_TIMEFRAME_MAP

try:
    import MetaTrader5 as mt5
except ImportError:  # pragma: no cover
    mt5 = None


logger = get_logger(__name__)


class MT5Gateway:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._connected = False
        self._lock = asyncio.Lock()
        self._missing_package_warned = False

    @property
    def connected(self) -> bool:
        return self._connected

    async def connect(self) -> bool:
        if mt5 is None:
            if not self._missing_package_warned:
                logger.warning("MetaTrader5 package not installed; live gateway is disabled.")
                self._missing_package_warned = True
            self._connected = False
            return False

        if not (self.settings.mt5_login and self.settings.mt5_password and self.settings.mt5_server):
            logger.warning("MT5 credentials are incomplete; refusing broker connection.")
            self._connected = False
            return False

        async with self._lock:
            if self._connected:
                return True

            def _initialize() -> bool:
                kwargs: dict[str, Any] = {"timeout": self.settings.mt5_timeout}
                if self.settings.mt5_path:
                    kwargs["path"] = self.settings.mt5_path
                initialized = mt5.initialize(**kwargs)
                if not initialized:
                    return False
                return mt5.login(
                    self.settings.mt5_login,
                    password=self.settings.mt5_password,
                    server=self.settings.mt5_server,
                )

            self._connected = await asyncio.to_thread(_initialize)
            if not self._connected:
                logger.error("Unable to initialize MetaTrader 5 terminal.")
            return self._connected

    async def shutdown(self) -> None:
        if mt5 is None or not self._connected:
            return
        await asyncio.to_thread(mt5.shutdown)
        self._connected = False

    async def ensure_connected(self) -> bool:
        if self._connected:
            return True
        return await self.connect()

    async def ensure_symbol(self, symbol: str) -> bool:
        if not await self.ensure_connected() or mt5 is None:
            return False
        return bool(await asyncio.to_thread(mt5.symbol_select, symbol, True))

    async def symbol_details(self, symbol: str) -> dict[str, float | int]:
        if not await self.ensure_connected() or mt5 is None:
            return {"digits": 5, "point": 0.00001, "contract_size": 100000.0}
        info = await asyncio.to_thread(mt5.symbol_info, symbol)
        if info is None:
            return {"digits": 5, "point": 0.00001, "contract_size": 100000.0}
        return {
            "digits": int(getattr(info, "digits", 5)),
            "point": float(getattr(info, "point", 0.00001) or 0.00001),
            "contract_size": float(getattr(info, "trade_contract_size", 100000.0) or 100000.0),
        }

    async def fetch_candles(self, symbol: str, timeframe: str, limit: int = 500) -> list[dict]:
        if not await self.ensure_connected() or mt5 is None:
            return []
        await self.ensure_symbol(symbol)

        timeframe_attr = getattr(mt5, MT5_TIMEFRAME_MAP[timeframe], None)
        rates = await asyncio.to_thread(mt5.copy_rates_from_pos, symbol, timeframe_attr, 0, limit)
        if rates is None:
            logger.warning("No candle data returned from MT5 for %s %s", symbol, timeframe)
            return []

        candles = []
        for rate in rates:
            candles.append(
                {
                    "timestamp": datetime.fromtimestamp(int(rate["time"]), tz=UTC),
                    "open": float(rate["open"]),
                    "high": float(rate["high"]),
                    "low": float(rate["low"]),
                    "close": float(rate["close"]),
                    "tick_volume": int(rate["tick_volume"]),
                    "spread": float(rate["spread"]),
                    "real_volume": int(rate["real_volume"]),
                }
            )
        return candles

    async def get_tick(self, symbol: str) -> dict | None:
        if not await self.ensure_connected() or mt5 is None:
            return None
        await self.ensure_symbol(symbol)
        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        if tick is None:
            return None
        return {
            "symbol": symbol,
            "bid": float(tick.bid),
            "ask": float(tick.ask),
            "spread": round(float(tick.ask - tick.bid), 5),
            "timestamp": datetime.fromtimestamp(int(tick.time), tz=UTC),
        }

    async def account_info(self) -> dict:
        if not await self.ensure_connected() or mt5 is None:
            return {"balance": 10_000.0, "equity": 10_000.0, "profit": 0.0}
        info = await asyncio.to_thread(mt5.account_info)
        if info is None:
            return {"balance": 10_000.0, "equity": 10_000.0, "profit": 0.0}
        return {"balance": float(info.balance), "equity": float(info.equity), "profit": float(info.profit)}

    def _position_to_dict(self, position: Any) -> dict[str, Any]:
        return {
            "ticket": int(getattr(position, "ticket", 0)),
            "symbol": getattr(position, "symbol", ""),
            "type": int(getattr(position, "type", 0)),
            "volume": float(getattr(position, "volume", 0.0)),
            "price_open": float(getattr(position, "price_open", 0.0)),
            "price_current": float(getattr(position, "price_current", 0.0)),
            "sl": float(getattr(position, "sl", 0.0)),
            "tp": float(getattr(position, "tp", 0.0)),
            "profit": float(getattr(position, "profit", 0.0)),
            "swap": float(getattr(position, "swap", 0.0)),
            "comment": getattr(position, "comment", ""),
            "time": datetime.fromtimestamp(int(getattr(position, "time", 0)), tz=UTC),
        }

    async def get_positions(self, symbol: str | None = None, ticket: int | None = None) -> list[dict[str, Any]]:
        if not await self.ensure_connected() or mt5 is None:
            return []
        if symbol:
            await self.ensure_symbol(symbol)

        def _positions() -> list[Any] | None:
            kwargs: dict[str, Any] = {}
            if symbol:
                kwargs["symbol"] = symbol
            if ticket:
                kwargs["ticket"] = ticket
            return mt5.positions_get(**kwargs)

        positions = await asyncio.to_thread(_positions)
        if not positions:
            return []
        return [self._position_to_dict(position) for position in positions]

    async def get_position(self, ticket: int) -> dict[str, Any] | None:
        positions = await self.get_positions(ticket=ticket)
        return positions[0] if positions else None

    async def modify_position(
        self,
        *,
        ticket: int,
        symbol: str,
        stop_loss: float,
        take_profit: float,
    ) -> dict[str, Any]:
        if not await self.ensure_connected() or mt5 is None:
            return {"success": False, "error": "MT5 not available"}
        await self.ensure_symbol(symbol)
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "symbol": symbol,
            "position": ticket,
            "sl": stop_loss,
            "tp": take_profit,
        }
        result = await asyncio.to_thread(mt5.order_send, request)
        if result is None:
            return {"success": False, "error": "order_send returned None"}
        return {
            "success": int(getattr(result, "retcode", 0)) == mt5.TRADE_RETCODE_DONE,
            "retcode": int(getattr(result, "retcode", 0)),
            "comment": getattr(result, "comment", ""),
        }

    async def close_position(
        self,
        *,
        ticket: int,
        symbol: str,
        side: str,
        volume: float,
        deviation: int,
        comment: str,
    ) -> dict[str, Any]:
        if not await self.ensure_connected() or mt5 is None:
            return {"success": False, "error": "MT5 not available"}
        await self.ensure_symbol(symbol)
        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        if tick is None:
            return {"success": False, "error": "Symbol tick unavailable"}

        order_type = mt5.ORDER_TYPE_SELL if side == "buy" else mt5.ORDER_TYPE_BUY
        price = tick.bid if side == "buy" else tick.ask
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "position": ticket,
            "volume": volume,
            "type": order_type,
            "price": price,
            "deviation": deviation,
            "magic": 20260515,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = await asyncio.to_thread(mt5.order_send, request)
        if result is None:
            return {"success": False, "error": "order_send returned None"}
        return {
            "success": int(getattr(result, "retcode", 0)) == mt5.TRADE_RETCODE_DONE,
            "ticket": int(getattr(result, "order", 0)),
            "deal": int(getattr(result, "deal", 0)),
            "price": float(price),
            "retcode": int(getattr(result, "retcode", 0)),
            "comment": getattr(result, "comment", ""),
        }

    async def get_deal_history(
        self,
        *,
        position_ticket: int | None = None,
        ticket: int | None = None,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        if not await self.ensure_connected() or mt5 is None:
            return []

        date_to = datetime.now(UTC)
        date_from = date_to - timedelta(days=days)

        def _history() -> list[Any] | None:
            kwargs: dict[str, Any] = {}
            if position_ticket is not None:
                kwargs["position"] = position_ticket
            if ticket is not None:
                kwargs["ticket"] = ticket
            return mt5.history_deals_get(date_from, date_to, **kwargs)

        deals = await asyncio.to_thread(_history)
        if not deals:
            return []

        history: list[dict[str, Any]] = []
        for deal in deals:
            history.append(
                {
                    "ticket": int(getattr(deal, "ticket", 0)),
                    "order": int(getattr(deal, "order", 0)),
                    "position_id": int(getattr(deal, "position_id", 0)),
                    "type": int(getattr(deal, "type", 0)),
                    "entry": int(getattr(deal, "entry", 0)),
                    "volume": float(getattr(deal, "volume", 0.0)),
                    "price": float(getattr(deal, "price", 0.0)),
                    "profit": float(getattr(deal, "profit", 0.0)),
                    "commission": float(getattr(deal, "commission", 0.0)),
                    "swap": float(getattr(deal, "swap", 0.0)),
                    "fee": float(getattr(deal, "fee", 0.0)),
                    "symbol": getattr(deal, "symbol", ""),
                    "comment": getattr(deal, "comment", ""),
                    "time": datetime.fromtimestamp(int(getattr(deal, "time", 0)), tz=UTC),
                }
            )
        return history

    async def place_order(
        self,
        *,
        symbol: str,
        side: str,
        volume: float,
        stop_loss: float,
        take_profit: float,
        deviation: int,
        comment: str,
    ) -> dict:
        if not await self.ensure_connected() or mt5 is None:
            return {"success": False, "error": "MT5 not available"}
        await self.ensure_symbol(symbol)

        tick = await asyncio.to_thread(mt5.symbol_info_tick, symbol)
        symbol_info = await asyncio.to_thread(mt5.symbol_info, symbol)
        if tick is None or symbol_info is None:
            return {"success": False, "error": "Symbol not available"}

        order_type = mt5.ORDER_TYPE_BUY if side == "buy" else mt5.ORDER_TYPE_SELL
        price = tick.ask if side == "buy" else tick.bid
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": stop_loss,
            "tp": take_profit,
            "deviation": deviation,
            "magic": 20260515,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = await asyncio.to_thread(mt5.order_send, request)
        if result is None:
            return {"success": False, "error": "order_send returned None"}
        position_ticket = int(getattr(result, "order", 0) or 0)
        if int(getattr(result, "retcode", 0)) == mt5.TRADE_RETCODE_DONE:
            positions = await self.get_positions(symbol=symbol)
            matched = [
                position
                for position in positions
                if position["type"] == order_type and abs(position["volume"] - volume) < 1e-6
            ]
            if matched:
                matched.sort(key=lambda position: position["time"])
                position_ticket = matched[-1]["ticket"]
        return {
            "success": int(getattr(result, "retcode", 0)) == mt5.TRADE_RETCODE_DONE,
            "ticket": position_ticket,
            "order_ticket": int(getattr(result, "order", 0)),
            "deal_ticket": int(getattr(result, "deal", 0)),
            "price": float(price),
            "retcode": int(getattr(result, "retcode", 0)),
            "comment": getattr(result, "comment", ""),
        }
