from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from backend.app.schemas.analysis import AnalysisResponse
from backend.app.services.analysis.indicators import (
    compute_indicators,
    detect_support_resistance,
    detect_trend,
    indicator_snapshot,
)
from backend.app.services.analysis.patterns import detect_patterns


@dataclass(slots=True)
class AnalysisEngine:
    def analyze(self, symbol: str, timeframe: str, candles: list[dict]) -> AnalysisResponse:
        frame = pd.DataFrame(candles)
        if frame.empty:
            raise ValueError("No candles available for analysis")

        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
        indicators = compute_indicators(frame).dropna().reset_index(drop=True)
        if indicators.empty:
            raise ValueError("Not enough candles to compute indicators")

        trend = detect_trend(indicators)
        supports, resistances = detect_support_resistance(indicators)
        patterns = detect_patterns(indicators)
        snapshot = indicator_snapshot(indicators)

        pattern_bias = 0.0
        for pattern in patterns:
            if pattern.classification == "bullish":
                pattern_bias += pattern.confidence
            elif pattern.classification == "bearish":
                pattern_bias -= pattern.confidence

        score = 0.0
        score += 0.35 if trend == "bullish" else -0.35 if trend == "bearish" else 0.0
        score += 0.15 if snapshot["rsi_14"] < 35 else -0.15 if snapshot["rsi_14"] > 65 else 0.0
        score += 0.2 if snapshot["macd_hist"] > 0 else -0.2
        score += pattern_bias * 0.2

        if score > 0.2:
            composite_signal = "buy"
        elif score < -0.2:
            composite_signal = "sell"
        else:
            composite_signal = "hold"

        confidence = min(max(abs(score), 0.05), 0.95)

        return AnalysisResponse(
            symbol=symbol,
            timeframe=timeframe,
            trend=trend,
            support_levels=supports,
            resistance_levels=resistances,
            indicators=snapshot,
            patterns=patterns,
            composite_signal=composite_signal,
            confidence=round(confidence, 4),
        )

