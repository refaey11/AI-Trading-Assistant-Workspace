from __future__ import annotations

import argparse
import json
from pathlib import Path
import pandas as pd

from .walk_forward import run_walk_forward


def main() -> int:
    parser = argparse.ArgumentParser(description="Frozen-parameter annual walk-forward research")
    parser.add_argument("--csv", required=True)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", required=True)
    parser.add_argument("--round-trip-cost-price", type=float, required=True)
    parser.add_argument("--initial-equity", type=float, default=10_000.0)
    parser.add_argument("--first-test-year", type=int, default=2018)
    parser.add_argument("--last-test-year", type=int, default=2024)
    parser.add_argument("--output", default="reports/walk_forward.json")
    args = parser.parse_args()

    frame = pd.read_csv(args.csv, parse_dates=["timestamp"])
    result = run_walk_forward(
        frame,
        symbol=args.symbol,
        timeframe=args.timeframe,
        round_trip_cost_price=args.round_trip_cost_price,
        initial_equity=args.initial_equity,
        first_test_year=args.first_test_year,
        last_test_year=args.last_test_year,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
