from __future__ import annotations

from datetime import datetime

import pandas as pd

from backend.app.schemas.analysis import PatternSignal


def _body_size(candle: pd.Series) -> float:
    return abs(float(candle["close"] - candle["open"]))


def _range_size(candle: pd.Series) -> float:
    return max(float(candle["high"] - candle["low"]), 1e-8)


def _signal(pattern: str, classification: str, candle: pd.Series, confidence: float) -> PatternSignal:
    probability = min(max(confidence * 0.92, 0.05), 0.99)
    timestamp = candle["timestamp"]
    if isinstance(timestamp, pd.Timestamp):
        timestamp = timestamp.to_pydatetime()
    return PatternSignal(
        pattern=pattern,
        classification=classification,
        confidence=round(confidence, 4),
        probability=round(probability, 4),
        timestamp=timestamp if isinstance(timestamp, datetime) else datetime.fromisoformat(str(timestamp)),
    )


def detect_patterns(frame: pd.DataFrame) -> list[PatternSignal]:
    if len(frame) < 5:
        return []

    signals: list[PatternSignal] = []
    c1 = frame.iloc[-1]
    c2 = frame.iloc[-2]
    c3 = frame.iloc[-3]

    body_1 = _body_size(c1)
    body_2 = _body_size(c2)
    range_1 = _range_size(c1)
    upper_wick = float(c1["high"] - max(c1["open"], c1["close"]))
    lower_wick = float(min(c1["open"], c1["close"]) - c1["low"])

    if c1["open"] < c1["close"] and c2["open"] > c2["close"] and c1["close"] > c2["open"] and c1["open"] < c2["close"]:
        signals.append(_signal("engulfing", "bullish", c1, 0.82))
    if c1["open"] > c1["close"] and c2["open"] < c2["close"] and c1["open"] > c2["close"] and c1["close"] < c2["open"]:
        signals.append(_signal("engulfing", "bearish", c1, 0.82))

    if body_1 / range_1 < 0.12:
        signals.append(_signal("doji", "neutral", c1, 0.63))

    if lower_wick > body_1 * 2.2 and upper_wick < body_1:
        signals.append(_signal("hammer", "bullish", c1, 0.76))
    if upper_wick > body_1 * 2.2 and lower_wick < body_1:
        signals.append(_signal("shooting_star", "bearish", c1, 0.76))

    if lower_wick > range_1 * 0.6 and body_1 / range_1 < 0.3:
        signals.append(_signal("pin_bar", "bullish", c1, 0.71))
    if upper_wick > range_1 * 0.6 and body_1 / range_1 < 0.3:
        signals.append(_signal("pin_bar", "bearish", c1, 0.71))

    small_middle = _body_size(c2) < _body_size(c3) * 0.5
    if c3["open"] > c3["close"] and small_middle and c1["close"] > ((c3["open"] + c3["close"]) / 2):
        signals.append(_signal("morning_star", "bullish", c1, 0.84))
    if c3["open"] < c3["close"] and small_middle and c1["close"] < ((c3["open"] + c3["close"]) / 2):
        signals.append(_signal("evening_star", "bearish", c1, 0.84))

    return signals

