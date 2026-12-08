from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
import pandas as pd

from .strategy import Candidate, generate_candidate
from .risk_adapter import evaluate_candidate


@dataclass(frozen=True)
class BacktestConfig:
    # Static fallback cost in instrument price units, round trip.
    # If the input frame contains round_trip_cost_price, its per-entry-bar
    # value overrides this fallback. Never infer broker costs from MT5 spread.
    round_trip_cost_price: float
    initial_equity: float = 10_000.0
    max_bars: int | None = None
    trade_start_utc: str | None = None


def _validated_frame(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"timestamp", "open", "high", "low", "close"}
    if not required.issubset(frame.columns):
        raise ValueError(f"MISSING_COLUMNS:{sorted(required - set(frame.columns))}")
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce")
    if data["timestamp"].isna().any():
        raise ValueError("INVALID_BACKTEST_TIMESTAMPS")
    years = data["timestamp"].dt.year
    if ((years < 2016) | (years > 2024)).any():
        raise ValueError("BACKTEST_DATA_OUTSIDE_GOVERNED_2016_2024_WINDOW;_2025_LOCKED")
    numeric = ["open", "high", "low", "close"]
    for col in numeric:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    if data[numeric].isna().any().any():
        raise ValueError("NON_NUMERIC_OR_NULL_OHLC")
    values = data[numeric].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("NON_FINITE_OHLC")
    if (data["high"] < data[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("INVALID_OHLC_HIGH")
    if (data["low"] > data[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("INVALID_OHLC_LOW")
    if (data[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("NON_POSITIVE_OHLC")
    if "round_trip_cost_price" in data.columns:
        data["round_trip_cost_price"] = pd.to_numeric(
            data["round_trip_cost_price"], errors="coerce"
        )
        costs = data["round_trip_cost_price"].to_numpy(dtype=float)
        if not np.isfinite(costs).all() or (costs < 0).any():
            raise ValueError("INVALID_PER_BAR_ROUND_TRIP_COST")
    if data["timestamp"].duplicated().any():
        raise ValueError("DUPLICATE_BACKTEST_TIMESTAMPS")
    if not data["timestamp"].is_monotonic_increasing:
        raise ValueError("NON_MONOTONIC_BACKTEST_TIMESTAMPS")
    data = data.reset_index(drop=True)
    return data


def run_backtest(frame: pd.DataFrame, symbol: str, timeframe: str, config: BacktestConfig) -> dict:
    """Chronological, one-position-at-a-time OHLC simulation.

    Signal is known only after bar i closes; entry is at bar i+1 open.
    If stop and target are both touched within one bar, stop wins (conservative).
    Per-bar round_trip_cost_price, when supplied, is a complete round-trip
    price-unit cost for the entry bar; otherwise the configured static fallback
    is used. No broker cost conversion is inferred here.
    """
    if not math.isfinite(config.round_trip_cost_price):
        raise ValueError("INVALID_STATIC_ROUND_TRIP_COST")
    if config.round_trip_cost_price < 0:
        raise ValueError("NEGATIVE_COST:INVALID_STATIC_ROUND_TRIP_COST")
    if not math.isfinite(config.initial_equity) or config.initial_equity <= 0:
        raise ValueError("INVALID_BACKTEST_RISK_CONFIGURATION")
    if config.max_bars is not None and (
        isinstance(config.max_bars, bool) or not isinstance(config.max_bars, int) or config.max_bars <= 0
    ):
        raise ValueError("MAX_BARS_MUST_BE_POSITIVE_INTEGER")

    data = _validated_frame(frame)
    trade_start = None
    if config.trade_start_utc is not None:
        trade_start = pd.to_datetime(config.trade_start_utc, utc=True, errors="coerce")
        if pd.isna(trade_start):
            raise ValueError("INVALID_TRADE_START_TIMESTAMP")
        if trade_start.year < 2016 or trade_start.year > 2024:
            raise ValueError("TRADE_START_OUTSIDE_GOVERNED_2016_2024_WINDOW;_2025_LOCKED")
    if len(data) < 222:
        return {"status": "INSUFFICIENT_HISTORY", "trades": [], "trade_count": 0}

    equity = float(config.initial_equity)
    peak_equity = equity
    trades: list[dict] = []
    prior_loss_streak = 0
    i = 220
    end = min(len(data) - 1, i + config.max_bars) if config.max_bars is not None else len(data) - 1
    while i < end:
        candidate = generate_candidate(data.iloc[: i + 1], symbol, timeframe)
        if candidate is None:
            i += 1
            continue
        if trade_start is not None and data.iloc[i]["timestamp"] < trade_start:
            i += 1
            continue
        entry_bar = i + 1
        entry = float(data.iloc[entry_bar]["open"])
        risk_distance = abs(candidate.entry - candidate.stop_loss)
        if risk_distance <= 0:
            i += 1
            continue
        side = candidate.side
        stop = entry - risk_distance if side == "BUY" else entry + risk_distance
        target = entry + 3.0 * risk_distance if side == "BUY" else entry - 3.0 * risk_distance
        executable_candidate = Candidate(
            timestamp=candidate.timestamp, symbol=symbol, timeframe=timeframe,
            side=side, entry=entry, stop_loss=stop, take_profit=target,
            atr=candidate.atr, reason=candidate.reason,
        )
        risk = evaluate_candidate(
            executable_candidate, equity=equity, peak_equity=peak_equity,
            prior_loss_streak=prior_loss_streak,
        )
        if not risk["risk_pass"]:
            if risk["reason"] == "DRAWDOWN_CIRCUIT_BREAKER":
                break
            i += 1
            continue
        exit_price = None
        exit_reason = None
        exit_bar = None
        for j in range(entry_bar, end + 1):
            bar = data.iloc[j]
            o, h, l = float(bar.open), float(bar.high), float(bar.low)
            if side == "BUY":
                if o <= stop:
                    exit_price, exit_reason = o, "STOP_GAP"
                elif o >= target:
                    exit_price, exit_reason = target, "TARGET_GAP_CONSERVATIVE"
                elif l <= stop:
                    exit_price, exit_reason = stop, "STOP"
                elif h >= target:
                    exit_price, exit_reason = target, "TARGET"
            else:
                if o >= stop:
                    exit_price, exit_reason = o, "STOP_GAP"
                elif o <= target:
                    exit_price, exit_reason = target, "TARGET_GAP_CONSERVATIVE"
                elif h >= stop:
                    exit_price, exit_reason = stop, "STOP"
                elif l <= target:
                    exit_price, exit_reason = target, "TARGET"
            if exit_reason is not None:
                exit_bar = j
                break
        if exit_price is None:
            exit_bar = end
            exit_price = float(data.iloc[end]["close"])
            exit_reason = "END_OF_TEST_MARK_TO_MARKET"
        gross_price = (exit_price - entry) if side == "BUY" else (entry - exit_price)
        cost_price = (
            float(data.iloc[entry_bar]["round_trip_cost_price"])
            if "round_trip_cost_price" in data.columns
            else config.round_trip_cost_price
        )
        gross_r = gross_price / risk_distance
        cost_r = cost_price / risk_distance
        net_r = gross_r - cost_r
        risk_cash = equity * risk["risk_percent"]
        pnl = risk_cash * net_r
        equity += pnl
        peak_equity = max(peak_equity, equity)
        prior_loss_streak = prior_loss_streak + 1 if net_r < 0 else 0
        trades.append({
            "signal_time": candidate.timestamp,
            "entry_time": data.iloc[entry_bar]["timestamp"].isoformat(),
            "exit_time": data.iloc[exit_bar]["timestamp"].isoformat(),
            "side": side,
            "entry": entry,
            "exit": exit_price,
            "exit_reason": exit_reason,
            "gross_r": gross_r,
            "cost_price": cost_price,
            "cost_r": cost_r,
            "net_r": net_r,
            "risk_percent": risk["risk_percent"],
            "risk_gate": risk["reason"],
            "pnl": pnl,
            "equity_after": equity,
        })
        i = exit_bar + 1

    wins = sum(1 for t in trades if t["net_r"] > 0)
    losses = sum(1 for t in trades if t["net_r"] < 0)
    total_net_r = sum(t["net_r"] for t in trades)
    peak = config.initial_equity
    max_dd = 0.0
    for trade in trades:
        peak = max(peak, trade["equity_after"])
        max_dd = max(max_dd, (peak - trade["equity_after"]) / peak)
    return {
        "status": "COMPLETED_RESEARCH_ONLY",
        "symbol": symbol,
        "timeframe": timeframe,
        "trade_count": len(trades),
        "wins": wins,
        "losses": losses,
        "win_rate": wins / len(trades) if trades else 0.0,
        "total_net_r": total_net_r,
        "initial_equity": config.initial_equity,
        "final_equity": equity,
        "return_pct": (equity / config.initial_equity - 1.0) * 100.0,
        "max_drawdown_pct": max_dd * 100.0,
        "round_trip_cost_price_fallback": config.round_trip_cost_price,
        "cost_source": "PER_ENTRY_BAR_COLUMN" if "round_trip_cost_price" in data.columns else "STATIC_CONFIG_FALLBACK",
        "cost_units": "instrument_price_units",
        "trades": trades,
        "execution_enabled": False,
        "canonical_risk_engine_used": True,
        "drawdown_circuit_breaker_pct": 5.0,
    }
