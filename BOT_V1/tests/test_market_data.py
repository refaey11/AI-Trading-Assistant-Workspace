from types import SimpleNamespace
import pytest

from bot_v1.market_data import MT5ReadOnlyFeed


class FakeMT5:
    TIMEFRAME_H1 = 1


def test_historical_intake_rejects_2025_before_requesting_data():
    feed = MT5ReadOnlyFeed(FakeMT5())
    feed.connected = True
    with pytest.raises(ValueError, match="2016_2024"):
        feed.fetch_historical_bars(
            "EURUSD", "H1",
            "2025-01-01T00:00:00Z",
            "2025-02-01T00:00:00Z",
        )


def test_historical_intake_requires_timezone_aware_dates():
    feed = MT5ReadOnlyFeed(FakeMT5())
    feed.connected = True
    with pytest.raises(ValueError, match="TIMEZONE_AWARE"):
        feed.fetch_historical_bars("EURUSD", "H1", "2016-01-01", "2016-02-01")


def test_snapshot_rejects_out_of_order_raw_mt5_bars():
    import numpy as np

    feed = MT5ReadOnlyFeed(FakeMT5())
    raw = np.array([
        (1577836800, 1.0, 1.1, 0.9, 1.0, 100, 2),
        (1577840400, 1.0, 1.1, 0.9, 1.0, 100, 2),
        (1577838600, 1.0, 1.1, 0.9, 1.0, 100, 2),
    ], dtype=[
        ("time", "i8"), ("open", "f8"), ("high", "f8"),
        ("low", "f8"), ("close", "f8"), ("tick_volume", "i8"),
        ("spread", "i8"),
    ])
    with pytest.raises(ValueError, match="NON_MONOTONIC_MT5_BAR_TIMESTAMPS"):
        feed._snapshot(raw, "EURUSD", "H1")


def test_snapshot_rejects_duplicate_raw_mt5_bars():
    import numpy as np

    feed = MT5ReadOnlyFeed(FakeMT5())
    raw = np.array([
        (1577836800, 1.0, 1.1, 0.9, 1.0, 100, 2),
        (1577836800, 1.0, 1.1, 0.9, 1.0, 100, 2),
    ], dtype=[
        ("time", "i8"), ("open", "f8"), ("high", "f8"),
        ("low", "f8"), ("close", "f8"), ("tick_volume", "i8"),
        ("spread", "i8"),
    ])
    with pytest.raises(ValueError, match="DUPLICATE_BAR_TIMESTAMPS"):
        feed._snapshot(raw, "EURUSD", "H1")
