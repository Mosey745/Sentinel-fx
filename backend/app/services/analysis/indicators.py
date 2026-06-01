from __future__ import annotations

import numpy as np
import pandas as pd


def compute_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    df = frame.copy()
    df["sma_20"] = df["close"].rolling(20).mean()
    df["ema_20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()

    delta = df["close"].diff()
    gains = delta.clip(lower=0).rolling(14).mean()
    losses = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gains / losses.replace(0, np.nan)
    df["rsi_14"] = 100 - (100 / (1 + rs))

    ema_fast = df["close"].ewm(span=12, adjust=False).mean()
    ema_slow = df["close"].ewm(span=26, adjust=False).mean()
    df["macd"] = ema_fast - ema_slow
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    rolling_std = df["close"].rolling(20).std()
    df["bb_mid"] = df["sma_20"]
    df["bb_upper"] = df["bb_mid"] + 2 * rolling_std
    df["bb_lower"] = df["bb_mid"] - 2 * rolling_std
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_mid"]

    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df["atr_14"] = tr.rolling(14).mean()

    df["volume_sma_20"] = df["tick_volume"].rolling(20).mean()
    df["volume_ratio"] = df["tick_volume"] / df["volume_sma_20"]
    df["returns"] = df["close"].pct_change()
    df["momentum_5"] = df["close"].pct_change(5)
    df["momentum_20"] = df["close"].pct_change(20)
    return df


def detect_trend(frame: pd.DataFrame) -> str:
    latest = frame.iloc[-1]
    if latest["ema_20"] > latest["ema_50"] and latest["macd_hist"] > 0:
        return "bullish"
    if latest["ema_20"] < latest["ema_50"] and latest["macd_hist"] < 0:
        return "bearish"
    return "sideways"


def detect_support_resistance(frame: pd.DataFrame, lookback: int = 50) -> tuple[list[float], list[float]]:
    window = frame.tail(lookback)
    pivot_low = window["low"].rolling(5, center=True).min()
    pivot_high = window["high"].rolling(5, center=True).max()

    supports = window.loc[window["low"] == pivot_low, "low"].round(5).dropna().unique().tolist()
    resistances = window.loc[window["high"] == pivot_high, "high"].round(5).dropna().unique().tolist()

    return sorted(supports)[-3:], sorted(resistances)[:3]


def indicator_snapshot(frame: pd.DataFrame) -> dict:
    latest = frame.iloc[-1]
    return {
        "rsi_14": round(float(latest["rsi_14"]), 4),
        "macd": round(float(latest["macd"]), 6),
        "macd_signal": round(float(latest["macd_signal"]), 6),
        "macd_hist": round(float(latest["macd_hist"]), 6),
        "sma_20": round(float(latest["sma_20"]), 5),
        "ema_20": round(float(latest["ema_20"]), 5),
        "ema_50": round(float(latest["ema_50"]), 5),
        "bb_upper": round(float(latest["bb_upper"]), 5),
        "bb_lower": round(float(latest["bb_lower"]), 5),
        "bb_width": round(float(latest["bb_width"]), 6),
        "atr_14": round(float(latest["atr_14"]), 5),
        "volume_ratio": round(float(latest["volume_ratio"]), 4),
        "momentum_5": round(float(latest["momentum_5"]), 6),
        "momentum_20": round(float(latest["momentum_20"]), 6),
    }

