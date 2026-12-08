from __future__ import annotations

import argparse
from pathlib import Path

from .market_data import MT5ReadOnlyFeed


def main() -> int:
    parser = argparse.ArgumentParser(description="Export governed 2016-2024 MT5 history (read-only)")
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", required=True, choices=["M5", "M15", "M30", "H1", "H4", "D1"])
    parser.add_argument("--from-utc", required=True, help="ISO-8601 with timezone, e.g. 2016-01-01T00:00:00Z")
    parser.add_argument("--to-utc", required=True, help="Exclusive end, ISO-8601 with timezone; must be before 2025")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    feed = MT5ReadOnlyFeed()
    try:
        feed.connect()
        snapshot = feed.fetch_historical_bars(args.symbol, args.timeframe, args.from_utc, args.to_utc)
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        snapshot.bars.to_csv(path, index=False)
        print(f"EXPORTED {len(snapshot.bars)} completed bars to {path}")
        print(f"RANGE {snapshot.bars.iloc[0]['timestamp']} -> {snapshot.bars.iloc[-1]['timestamp']}")
        return 0
    finally:
        feed.close()


if __name__ == "__main__":
    raise SystemExit(main())
