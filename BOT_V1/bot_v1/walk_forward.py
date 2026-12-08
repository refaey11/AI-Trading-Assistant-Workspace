from __future__ import annotations

from dataclasses import asdict
import math
import pandas as pd

from .backtest import BacktestConfig, run_backtest


def run_walk_forward(
    frame: pd.DataFrame,
    *,
    symbol: str,
    timeframe: str,
    round_trip_cost_price: float,
    initial_equity: float = 10_000.0,
    first_test_year: int = 2018,
    last_test_year: int = 2024,
) -> dict:
    """Expanding-history, annual out-of-sample folds with frozen strategy rules.

    Each test year receives all earlier bars as indicator warm-up/history, but
    entries are permitted only from Jan 1 of that test year. No parameter
    optimization or 2025 data is accepted. Fold equity is reset to initial
    equity so yearly returns are independent, not a compounded portfolio curve.
    """
    if not math.isfinite(round_trip_cost_price) or round_trip_cost_price < 0:
        raise ValueError("INVALID_WALK_FORWARD_COST")
    if not math.isfinite(initial_equity) or initial_equity <= 0:
        raise ValueError("INVALID_WALK_FORWARD_EQUITY")
    if isinstance(first_test_year, bool) or isinstance(last_test_year, bool):
        raise ValueError("INVALID_WALK_FORWARD_YEAR_RANGE")
    if first_test_year < 2016 or last_test_year > 2024 or first_test_year > last_test_year:
        raise ValueError("WALK_FORWARD_YEARS_MUST_BE_WITHIN_2016_2024;_2025_LOCKED")

    data = frame.copy()
    if "timestamp" not in data.columns:
        raise ValueError("MISSING_COLUMNS:['timestamp']")
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce")
    if data["timestamp"].isna().any():
        raise ValueError("INVALID_WALK_FORWARD_TIMESTAMPS")
    years = data["timestamp"].dt.year
    if ((years < 2016) | (years > 2024)).any():
        raise ValueError("WALK_FORWARD_DATA_OUTSIDE_GOVERNED_2016_2024_WINDOW;_2025_LOCKED")
    if data["timestamp"].duplicated().any():
        raise ValueError("DUPLICATE_WALK_FORWARD_TIMESTAMPS")
    if not data["timestamp"].is_monotonic_increasing:
        raise ValueError("NON_MONOTONIC_WALK_FORWARD_TIMESTAMPS")

    folds = []
    for year in range(first_test_year, last_test_year + 1):
        fold_data = data.loc[data["timestamp"] < pd.Timestamp(year + 1, 1, 1, tz="UTC")].copy()
        if fold_data.empty or fold_data["timestamp"].dt.year.max() < year:
            folds.append({"test_year": year, "status": "NO_TEST_DATA", "trade_count": 0})
            continue
        result = run_backtest(
            fold_data,
            symbol,
            timeframe,
            BacktestConfig(
                round_trip_cost_price=round_trip_cost_price,
                initial_equity=initial_equity,
                trade_start_utc=f"{year}-01-01T00:00:00Z",
            ),
        )
        folds.append({
            "test_year": year,
            "status": result.get("status"),
            "trade_count": result.get("trade_count", 0),
            "wins": result.get("wins", 0),
            "losses": result.get("losses", 0),
            "win_rate": result.get("win_rate", 0.0),
            "total_net_r": result.get("total_net_r", 0.0),
            "return_pct": result.get("return_pct", 0.0),
            "max_drawdown_pct": result.get("max_drawdown_pct", 0.0),
            "cost_source": result.get("cost_source"),
        })

    tested = [f for f in folds if f["status"] == "COMPLETED_RESEARCH_ONLY"]
    total_trades = sum(f["trade_count"] for f in tested)
    total_wins = sum(f["wins"] for f in tested)
    total_losses = sum(f["losses"] for f in tested)
    return {
        "status": "COMPLETED_WALK_FORWARD_RESEARCH_ONLY" if tested else "NO_COMPLETED_TEST_FOLDS",
        "symbol": symbol,
        "timeframe": timeframe,
        "strategy_parameters_optimized": False,
        "fold_method": "EXPANDING_HISTORY_ANNUAL_TEST_WINDOWS",
        "fold_equity_policy": "RESET_TO_INITIAL_EQUITY_EACH_YEAR;_NOT_COMPOUNDED",
        "first_test_year": first_test_year,
        "last_test_year": last_test_year,
        "trade_count": total_trades,
        "wins": total_wins,
        "losses": total_losses,
        "win_rate": total_wins / total_trades if total_trades else 0.0,
        "sum_annual_net_r_non_compounded": sum(f.get("total_net_r", 0.0) for f in tested),
        "folds": folds,
        "execution_enabled": False,
        "oos_2025_used": False,
        "profitability_proven": False,
    }
