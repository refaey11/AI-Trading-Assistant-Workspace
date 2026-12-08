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
