import pandas as pd
import pytest

from bot_v1 import walk_forward


def _frame():
    return pd.DataFrame({
        "timestamp": pd.to_datetime([
            "2017-01-01T00:00:00Z",
            "2018-01-01T00:00:00Z",
            "2019-06-01T00:00:00Z",
            "2020-01-01T00:00:00Z",
        ], utc=True),
        "open": [1.0] * 4,
        "high": [1.1] * 4,
        "low": [0.9] * 4,
        "close": [1.0] * 4,
    })


def test_walk_forward_uses_expanding_history_and_year_specific_entry_gate(monkeypatch):
    calls = []

    def fake_backtest(frame, symbol, timeframe, config):
        calls.append((frame["timestamp"].min(), frame["timestamp"].max(), config.trade_start_utc))
        return {
            "status": "COMPLETED_RESEARCH_ONLY",
            "trade_count": 2,
            "wins": 1,
            "losses": 1,
            "win_rate": 0.5,
            "total_net_r": 0.25,
            "return_pct": 1.0,
            "max_drawdown_pct": 2.0,
            "cost_source": "STATIC_CONFIG_FALLBACK",
        }

    monkeypatch.setattr(walk_forward, "run_backtest", fake_backtest)
    result = walk_forward.run_walk_forward(
        _frame(), symbol="EURUSD", timeframe="H1",
        round_trip_cost_price=0.0002, first_test_year=2018, last_test_year=2020,
    )
    assert len(calls) == 3
    assert calls[0][0].year == 2017
    assert calls[0][2] == "2018-01-01T00:00:00Z"
    assert calls[1][1].year == 2019
    assert calls[1][2] == "2019-01-01T00:00:00Z"
    assert calls[2][1].year == 2020
    assert result["trade_count"] == 6
    assert result["strategy_parameters_optimized"] is False
    assert result["oos_2025_used"] is False


def test_walk_forward_rejects_2025_data():
    frame = _frame()
    frame.loc[len(frame)] = [pd.Timestamp("2025-01-01T00:00:00Z"), 1, 1.1, 0.9, 1]
    with pytest.raises(ValueError, match="2025_LOCKED"):
        walk_forward.run_walk_forward(
            frame, symbol="EURUSD", timeframe="H1",
            round_trip_cost_price=0.0002,
        )


def test_walk_forward_rejects_non_monotonic_timestamps():
    frame = _frame().iloc[[0, 2, 1, 3]].reset_index(drop=True)
    with pytest.raises(ValueError, match="NON_MONOTONIC"):
        walk_forward.run_walk_forward(
            frame, symbol="EURUSD", timeframe="H1",
            round_trip_cost_price=0.0002,
        )


def test_walk_forward_rejects_invalid_year_range():
    with pytest.raises(ValueError, match="2025_LOCKED"):
        walk_forward.run_walk_forward(
            _frame(), symbol="EURUSD", timeframe="H1",
            round_trip_cost_price=0.0002, first_test_year=2025, last_test_year=2025,
        )
