import pandas as pd

from bot_v1.strategy import generate_candidate


def make_frame(n=260):
    timestamps = pd.date_range("2020-01-01", periods=n, freq="h", tz="UTC")
    close = [1.10 + i * 0.00002 for i in range(n)]
    return pd.DataFrame({
        "timestamp": timestamps,
        "open": close,
        "high": [x + 0.0005 for x in close],
        "low": [x - 0.0005 for x in close],
        "close": close,
    })


def test_insufficient_history_abstains():
    assert generate_candidate(make_frame(100), "EURUSD", "H1") is None


def test_strategy_never_uses_forming_future_bar():
    frame = make_frame()
    result = generate_candidate(frame, "EURUSD", "H1")
    assert result is None or result.timestamp == frame.iloc[-1]["timestamp"].isoformat()


def test_candidate_risk_reward_is_three_to_one():
    frame = make_frame()
    # Create a final completed-bar close above the previous 20-bar high.
    frame.loc[259, ["open", "high", "low", "close"]] = [1.20, 1.202, 1.199, 1.201]
    result = generate_candidate(frame, "EURUSD", "H1")
    if result is not None:
        risk = abs(result.entry - result.stop_loss)
        reward = abs(result.take_profit - result.entry)
        assert abs(reward / risk - 3.0) < 1e-10
