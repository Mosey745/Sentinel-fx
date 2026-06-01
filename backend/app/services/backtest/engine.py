from __future__ import annotations

from dataclasses import dataclass

from backend.app.schemas.backtest import BacktestResult
from backend.app.services.ai.model_service import TradeQualityModelService
from backend.app.services.analysis.analysis_engine import AnalysisEngine


@dataclass(slots=True)
class BacktestEngine:
    analysis_engine: AnalysisEngine
    trade_quality_model: TradeQualityModelService

    def run(
        self,
        *,
        symbol: str,
        timeframe: str,
        candles: list[dict],
        initial_balance: float,
        risk_pct: float,
    ) -> BacktestResult:
        if len(candles) < 120:
            raise ValueError("At least 120 candles are required for backtesting")

        balance = initial_balance
        peak = initial_balance
        equity_curve = [balance]
        trades = 0
        wins = 0
        gross_profit = 0.0
        gross_loss = 0.0
        r_multiples: list[float] = []

        for index in range(80, len(candles) - 3):
            window = candles[: index + 1]
            analysis = self.analysis_engine.analyze(symbol, timeframe, window)
            if analysis.composite_signal == "hold":
                equity_curve.append(balance)
                continue

            latest = window[-1]
            features = {
                **analysis.indicators,
                "trend_bias": 1.0 if analysis.trend == "bullish" else -1.0 if analysis.trend == "bearish" else 0.0,
                "pattern_bias": sum(
                    pattern.confidence if pattern.classification == "bullish" else -pattern.confidence
                    for pattern in analysis.patterns
                ),
                "close": latest["close"],
                "returns": 0.0,
            }
            prediction = self.trade_quality_model.predict(features)
            if prediction.label != "approve":
                equity_curve.append(balance)
                continue

            entry = latest["close"]
            atr = analysis.indicators["atr_14"]
            direction = 1 if analysis.composite_signal == "buy" else -1
            stop = entry - direction * atr
            target = entry + direction * atr * 2
            risk_amount = balance * (risk_pct / 100)
            next_bars = candles[index + 1 : index + 4]
            outcome = 0.0

            for candle in next_bars:
                if direction == 1:
                    if candle["low"] <= stop:
                        outcome = -1.0
                        break
                    if candle["high"] >= target:
                        outcome = 2.0
                        break
                else:
                    if candle["high"] >= stop:
                        outcome = -1.0
                        break
                    if candle["low"] <= target:
                        outcome = 2.0
                        break

            if outcome == 0.0 and next_bars:
                last_close = next_bars[-1]["close"]
                realized_r = ((last_close - entry) * direction) / max(atr, 1e-6)
                outcome = max(min(realized_r, 2.0), -1.0)

            trades += 1
            pnl = risk_amount * outcome
            balance += pnl
            peak = max(peak, balance)
            equity_curve.append(balance)
            r_multiples.append(outcome)
            if pnl > 0:
                wins += 1
                gross_profit += pnl
            elif pnl < 0:
                gross_loss += abs(pnl)

        drawdowns = [((max(equity_curve[: i + 1]) - value) / max(equity_curve[: i + 1])) * 100 for i, value in enumerate(equity_curve)]
        win_rate = (wins / trades) * 100 if trades else 0.0
        if gross_loss:
            profit_factor = gross_profit / gross_loss
        elif gross_profit > 0:
            profit_factor = gross_profit
        else:
            profit_factor = 0.0
        avg_r = sum(r_multiples) / len(r_multiples) if r_multiples else 0.0

        return BacktestResult(
            trades=trades,
            win_rate=round(win_rate, 2),
            profit_factor=round(profit_factor, 2),
            total_return_pct=round(((balance - initial_balance) / initial_balance) * 100, 2),
            max_drawdown_pct=round(max(drawdowns) if drawdowns else 0.0, 2),
            average_r_multiple=round(avg_r, 2),
            equity_curve=[round(value, 2) for value in equity_curve],
        )
