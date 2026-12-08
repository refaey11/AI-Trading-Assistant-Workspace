from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .backtest import BacktestConfig, run_backtest


def main() -> int:
    parser = argparse.ArgumentParser(description="Run research-only chronological OHLC backtest")
    parser.add_argument("--csv", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", required=True)
    parser.add_argument("--round-trip-cost-price", type=float, required=True,
                        help="Broker spread + commission equivalent + slippage in instrument price units")
    parser.add_argument("--output", default="reports/backtest.json")
    args = parser.parse_args()
    frame = pd.read_csv(args.csv, parse_dates=["timestamp"])
    if frame["timestamp"].dt.tz is None:
        frame["timestamp"] = frame["timestamp"].dt.tz_localize("UTC")
    if (frame["timestamp"].dt.year == 2025).any():
        raise SystemExit("OOS_2025_DATA_DETECTED_AND_REJECTED")
    if (frame["timestamp"].dt.year < 2016).any() or (frame["timestamp"].dt.year > 2024).any():
        raise SystemExit("BACKTEST_DATA_OUTSIDE_GOVERNED_2016_2024_WINDOW")
    result = run_backtest(frame, args.symbol, args.timeframe,
                          BacktestConfig(round_trip_cost_price=args.round_trip_cost_price))
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "trades"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
