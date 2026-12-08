from __future__ import annotations

from dataclasses import dataclass
import pandas as pd


@dataclass(frozen=True)
class Candidate:
    timestamp: str
    symbol: str
    timeframe: str
    side: str
    entry: float
    stop_loss: float
    take_profit: float
    atr: float
    reason: str
    strategy_id: str = "EMA_TREND_PRIOR_RANGE_BREAKOUT_RESEARCH_V1"


def _atr(frame: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = frame["close"].shift(1)
    tr = pd.concat(
        [
            frame["high"] - frame["low"],
            (frame["high"] - prev_close).abs(),
            (frame["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.rolling(period, min_periods=period).mean()


def generate_candidate(frame: pd.DataFrame, symbol: str, timeframe: str) -> Candidate | None:
    """Research-only rule; uses the last completed bar and prior data only."""
    required = {"timestamp", "open", "high", "low", "close"}
    if not required.issubset(frame.columns) or len(frame) < 220:
        return None
    data = frame.copy().reset_index(drop=True)
    close = data["close"]
    fast = close.ewm(span=50, adjust=False).mean()
    slow = close.ewm(span=200, adjust=False).mean()
    atr = _atr(data)
    i = len(data) - 1
    if pd.isna(atr.iloc[i]) or atr.iloc[i] <= 0:
        return None

    # Prior 20-bar range excludes the signal bar: no look-ahead.
    prior_high = data["high"].iloc[i - 20:i].max()
    prior_low = data["low"].iloc[i - 20:i].min()
    last = data.iloc[i]
    side = None
    if fast.iloc[i] > slow.iloc[i] and last["close"] > prior_high:
        side = "BUY"
    elif fast.iloc[i] < slow.iloc[i] and last["close"] < prior_low:
        side = "SELL"
    if side is None:
        return None

    entry = float(last["close"])
    risk_distance = 2.0 * float(atr.iloc[i])
    reward_distance = 3.0 * risk_distance
    if side == "BUY":
        sl, tp = entry - risk_distance, entry + reward_distance
    else:
        sl, tp = entry + risk_distance, entry - reward_distance
    ts = pd.Timestamp(last["timestamp"])
    return Candidate(
        timestamp=ts.isoformat(),
        symbol=symbol,
        timeframe=timeframe,
        side=side,
        entry=entry,
        stop_loss=sl,
        take_profit=tp,
        atr=float(atr.iloc[i]),
        reason="EMA50/EMA200 trend aligned; close broke prior 20 completed-bar range",
    )
