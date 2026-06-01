import pandas as pd

from backend.app.services.analysis.patterns import detect_patterns


def test_detect_patterns_identifies_doji():
    candles = []
    for index in range(5):
        candles.append(
            {
                "timestamp": f"2025-01-01T00:0{index}:00+00:00",
                "open": 1.10,
                "high": 1.101,
                "low": 1.099,
                "close": 1.10002 if index == 4 else 1.1004,
                "tick_volume": 100,
            }
        )
    signals = detect_patterns(pd.DataFrame(candles))
    assert any(signal.pattern == "doji" for signal in signals)

