from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from backend.app.core.config import Settings
from backend.app.schemas.trading import TradingDecision


@dataclass
class RiskManager:
    settings: Settings
    peak_equity: float = 10_000.0
    current_day: date = field(default_factory=lambda: datetime.now(UTC).date())
    daily_pnl: float = 0.0
    consecutive_losses: int = 0
    shutdown_triggered: bool = False
    cooldown_until: dict[str, datetime] = field(default_factory=dict)

    def _pip_size(self, symbol: str) -> float:
        return 0.01 if "JPY" in symbol.upper() else 0.0001

    def position_size(self, symbol: str, balance: float, risk_pct: float, entry: float, stop: float) -> tuple[float, float]:
        risk_amount = balance * (risk_pct / 100)
        stop_distance = max(abs(entry - stop), self._pip_size(symbol))
        stop_pips = stop_distance / self._pip_size(symbol)
        pip_value_per_lot = 9.5
        lots = risk_amount / max(stop_pips * pip_value_per_lot, 1e-6)
        return round(max(lots, 0.01), 2), round(risk_amount, 2)

    def evaluate_trade(
        self,
        *,
        symbol: str,
        balance: float,
        equity: float,
        open_trades: int,
        side: str,
        entry: float,
        stop: float,
        spread: float,
        risk_pct: float,
    ) -> TradingDecision:
        if self.shutdown_triggered:
            return TradingDecision(approved=False, reason="Risk shutdown is active", size=0.0, risk_amount=0.0, slippage_limit=0.0)
        if open_trades >= self.settings.max_open_trades:
            return TradingDecision(approved=False, reason="Max open trades reached", size=0.0, risk_amount=0.0, slippage_limit=0.0)
        if spread > self.settings.spread_limit_pips * self._pip_size(symbol):
            return TradingDecision(approved=False, reason="Spread limit exceeded", size=0.0, risk_amount=0.0, slippage_limit=0.0)

        if self.current_day != datetime.now(UTC).date():
            self.current_day = datetime.now(UTC).date()
            self.daily_pnl = 0.0
            self.consecutive_losses = 0

        if self.daily_pnl <= -(balance * self.settings.max_daily_loss_pct / 100):
            self.shutdown_triggered = True
            return TradingDecision(approved=False, reason="Daily loss limit breached", size=0.0, risk_amount=0.0, slippage_limit=0.0)

        self.peak_equity = max(self.peak_equity, equity)
        drawdown_pct = ((self.peak_equity - equity) / self.peak_equity) * 100 if self.peak_equity else 0.0
        if drawdown_pct >= self.settings.max_drawdown_pct:
            self.shutdown_triggered = True
            return TradingDecision(approved=False, reason="Drawdown protection engaged", size=0.0, risk_amount=0.0, slippage_limit=0.0)

        cooldown_expiry = self.cooldown_until.get(symbol)
        if cooldown_expiry and cooldown_expiry > datetime.now(UTC):
            return TradingDecision(approved=False, reason="Symbol cooldown active", size=0.0, risk_amount=0.0, slippage_limit=0.0)

        size, risk_amount = self.position_size(symbol, balance, risk_pct, entry, stop)
        return TradingDecision(
            approved=True,
            reason=f"{side.title()} trade approved",
            size=size,
            risk_amount=risk_amount,
            slippage_limit=self.settings.slippage_pips,
        )

    def register_trade_outcome(self, symbol: str, pnl: float, balance: float) -> None:
        self.daily_pnl += pnl
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0

        if self.consecutive_losses >= 3:
            self.cooldown_until[symbol] = datetime.now(UTC) + timedelta(minutes=self.settings.cooldown_minutes)

        if self.daily_pnl <= -(balance * self.settings.max_daily_loss_pct / 100):
            self.shutdown_triggered = True

