from datetime import UTC, datetime, timedelta

import pytest


@pytest.fixture
def sample_candles() -> list[dict]:
    start = datetime(2025, 1, 1, tzinfo=UTC)
    candles: list[dict] = []
    price = 1.1000
    for index in range(180):
        drift = 0.0003 if index % 7 else -0.00015
        open_price = price
        high = open_price + 0.0008
        low = open_price - 0.0006
        close = open_price + drift
        candles.append(
            {
                "timestamp": start + timedelta(minutes=15 * index),
                "open": round(open_price, 5),
                "high": round(high, 5),
                "low": round(low, 5),
                "close": round(close, 5),
                "tick_volume": 100 + index,
                "spread": 0.00012,
                "real_volume": 100 + index,
            }
        )
        price = close
    return candles

