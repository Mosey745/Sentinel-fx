from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import UTC, datetime, timedelta
import math

from backend.app.core.config import Settings
from backend.app.core.logging import get_logger
from backend.app.services.market.mt5_client import MT5Gateway
from backend.app.utils.timeframes import TIMEFRAME_TO_MINUTES
from backend.app.utils.websocket_manager import WebSocketManager


logger = get_logger(__name__)


class MarketDataEngine:
    def __init__(self, settings: Settings, gateway: MT5Gateway, websocket_manager: WebSocketManager) -> None:
        self.settings = settings
        self.gateway = gateway
        self.websocket_manager = websocket_manager
        self._candles: dict[str, list[dict]] = defaultdict(list)
        self._ticks: dict[str, dict] = {}
        self._tasks: list[asyncio.Task] = []
        self._running = False

    def _cache_key(self, symbol: str, timeframe: str) -> str:
        return f"{symbol}:{timeframe}"

    def _generate_synthetic_candles(self, symbol: str, timeframe: str, limit: int) -> list[dict]:
        minutes = TIMEFRAME_TO_MINUTES[timeframe]
        now = datetime.now(UTC)
        aligned_minute = (now.minute // minutes) * minutes
        aligned = now.replace(minute=aligned_minute, second=0, microsecond=0)
        step = timedelta(minutes=minutes)
        start = aligned - step * (limit - 1)
        seed = sum(ord(char) for char in f"{symbol}:{timeframe}")
        base = 1.05 + (seed % 250) / 10_000

        candles: list[dict] = []
        previous_close = base
        for index in range(limit):
            timestamp = start + step * index
            wave = math.sin((index + seed) / 5.0) * 0.0009
            trend = index * 0.00003
            drift = math.cos((index + seed) / 11.0) * 0.0002
            close = base + trend + wave + drift
            open_price = previous_close
            high = max(open_price, close) + 0.00035 + abs(math.sin(index + seed)) * 0.00015
            low = min(open_price, close) - 0.00035 - abs(math.cos(index + seed)) * 0.00015
            candles.append(
                {
                    "timestamp": timestamp,
                    "open": round(open_price, 5),
                    "high": round(high, 5),
                    "low": round(low, 5),
                    "close": round(close, 5),
                    "tick_volume": 100 + ((index + seed) % 40) * 8,
                    "spread": 0.00012,
                    "real_volume": 100 + ((index + seed) % 40) * 8,
                }
            )
            previous_close = close
        return candles

    async def _fallback_candles(self, symbol: str, timeframe: str, limit: int) -> list[dict]:
        candles = self._generate_synthetic_candles(symbol, timeframe, limit)
        self._candles[self._cache_key(symbol, timeframe)] = candles
        return candles

    async def _fallback_tick(self, symbol: str) -> dict:
        timeframe = "M1"
        candles = await self.get_candles(symbol, timeframe, limit=2)
        last_close = candles[-1]["close"] if candles else 1.1000
        tick = {
            "symbol": symbol,
            "bid": round(last_close - 0.00006, 5),
            "ask": round(last_close + 0.00006, 5),
            "spread": 0.00012,
            "timestamp": datetime.now(UTC),
        }
        self._ticks[symbol] = tick
        return tick

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        symbols = self.settings.default_symbols or [self.settings.default_symbol]
        for symbol in symbols:
            for timeframe in self.settings.default_timeframes:
                self._tasks.append(asyncio.create_task(self._poll_candles(symbol, timeframe)))
            self._tasks.append(asyncio.create_task(self._poll_ticks(symbol)))

    async def stop(self) -> None:
        self._running = False
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

    async def _poll_candles(self, symbol: str, timeframe: str) -> None:
        while self._running:
            try:
                candles = await self.gateway.fetch_candles(symbol, timeframe, limit=500)
                if not candles and self.settings.paper_trading:
                    candles = await self._fallback_candles(symbol, timeframe, 500)
                if candles:
                    self._candles[self._cache_key(symbol, timeframe)] = candles
                    await self.websocket_manager.broadcast(
                        "market",
                        {"type": "candles", "symbol": symbol, "timeframe": timeframe, "data": candles[-5:]},
                    )
            except Exception as exc:  # pragma: no cover
                logger.exception("Candle polling failed for %s %s: %s", symbol, timeframe, exc)
            await asyncio.sleep(5)

    async def _poll_ticks(self, symbol: str) -> None:
        while self._running:
            try:
                tick = await self.gateway.get_tick(symbol)
                if not tick and self.settings.paper_trading:
                    tick = await self._fallback_tick(symbol)
                if tick:
                    self._ticks[symbol] = tick
                    await self.websocket_manager.broadcast("ticks", {"type": "tick", "data": tick})
            except Exception as exc:  # pragma: no cover
                logger.exception("Tick polling failed for %s: %s", symbol, exc)
            await asyncio.sleep(1)

    async def get_candles(self, symbol: str, timeframe: str, limit: int = 250) -> list[dict]:
        key = self._cache_key(symbol, timeframe)
        if key not in self._candles:
            candles = await self.gateway.fetch_candles(symbol, timeframe, limit=max(limit, 250))
            if not candles and self.settings.paper_trading:
                candles = await self._fallback_candles(symbol, timeframe, max(limit, 250))
            elif candles:
                self._candles[key] = candles
        return self._candles.get(key, [])[-limit:]

    async def latest_tick(self, symbol: str) -> dict | None:
        if symbol not in self._ticks:
            tick = await self.gateway.get_tick(symbol)
            if not tick and self.settings.paper_trading:
                tick = await self._fallback_tick(symbol)
            self._ticks[symbol] = tick or {}
        return self._ticks.get(symbol) or None
