from __future__ import annotations

import pandas as pd

from backend.app.schemas.analysis import AnalysisResponse


FEATURE_COLUMNS = [
    "close",
    "returns",
    "momentum_5",
    "momentum_20",
    "rsi_14",
    "macd",
    "macd_hist",
    "ema_gap",
    "bb_width",
    "atr_14",
    "volume_ratio",
    "trend_bias",
    "pattern_bias",
]


def build_feature_dict(frame: pd.DataFrame, analysis: AnalysisResponse) -> dict[str, float]:
    latest = frame.iloc[-1]
    pattern_bias = 0.0
    for pattern in analysis.patterns:
        if pattern.classification == "bullish":
            pattern_bias += pattern.confidence
        elif pattern.classification == "bearish":
            pattern_bias -= pattern.confidence

    trend_bias = 1.0 if analysis.trend == "bullish" else -1.0 if analysis.trend == "bearish" else 0.0

    return {
        "close": float(latest["close"]),
        "returns": float(latest.get("returns", 0.0)),
        "momentum_5": float(latest.get("momentum_5", 0.0)),
        "momentum_20": float(latest.get("momentum_20", 0.0)),
        "rsi_14": float(latest["rsi_14"]),
        "macd": float(latest["macd"]),
        "macd_hist": float(latest["macd_hist"]),
        "ema_gap": float(latest["ema_20"] - latest["ema_50"]),
        "bb_width": float(latest["bb_width"]),
        "atr_14": float(latest["atr_14"]),
        "volume_ratio": float(latest["volume_ratio"]),
        "trend_bias": trend_bias,
        "pattern_bias": pattern_bias,
    }

