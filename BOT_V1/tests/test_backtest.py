import pandas as pd
import pytest

from bot_v1.backtest import BacktestConfig, run_backtest


def test_backtest_rejects_negative_cost():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="NEGATIVE_COST"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(-0.0001))


def test_backtest_abstains_on_insufficient_history():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=100, freq="h", tz="UTC"),
        "open": [1.0] * 100,
        "high": [1.01] * 100,
        "low": [0.99] * 100,
        "close": [1.0] * 100,
    })
    result = run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))
    assert result["status"] == "INSUFFICIENT_HISTORY"
    assert result["trade_count"] == 0


def test_backtest_never_enables_execution():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    result = run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))
    assert result["execution_enabled"] is False

def test_backtest_rejects_2025_even_when_called_as_library():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="2025_LOCKED"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))


def test_backtest_rejects_non_finite_ohlc():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 229 + [float("inf")],
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="NON_FINITE_OHLC"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))


def test_backtest_rejects_inconsistent_ohlc():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [0.9] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="INVALID_OHLC_HIGH"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))


def test_backtest_rejects_invalid_per_bar_cost():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
        "round_trip_cost_price": [0.0002] * 229 + [-0.0001],
    })
    with pytest.raises(ValueError, match="INVALID_PER_BAR_ROUND_TRIP_COST"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))


def test_backtest_rejects_zero_max_bars():
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2020-01-01", periods=230, freq="h", tz="UTC"),
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="MAX_BARS_MUST_BE_POSITIVE_INTEGER"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002, max_bars=0))


def test_backtest_rejects_out_of_order_timestamps_instead_of_sorting():
    frame = pd.DataFrame({
        "timestamp": list(pd.date_range("2020-01-01", periods=229, freq="h", tz="UTC"))
        + [pd.Timestamp("2020-01-01T00:00:00Z")],
        "open": [1.0] * 230,
        "high": [1.01] * 230,
        "low": [0.99] * 230,
        "close": [1.0] * 230,
    })
    with pytest.raises(ValueError, match="NON_MONOTONIC_BACKTEST_TIMESTAMPS"):
        run_backtest(frame, "EURUSD", "H1", BacktestConfig(0.0002))
