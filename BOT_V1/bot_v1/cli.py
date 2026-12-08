from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

from .market_data import MT5ReadOnlyFeed
from .strategy import generate_candidate
from .risk_adapter import evaluate_candidate
from .position_sizing import calculate_volume_lots
from .risk_state import RiskStateStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only MT5 market monitor")
    parser.add_argument("--symbol", default="EURUSD")
    parser.add_argument("--timeframe", default="H1", choices=["M5", "M15", "M30", "H1", "H4", "D1"])
    parser.add_argument("--bars", type=int, default=500)
    parser.add_argument("--output", default="reports/decisions.jsonl")
    parser.add_argument("--equity", type=float, default=None, help="Optional explicit equity override")
    parser.add_argument("--risk-state", default="state/risk_state.json", help="Local persistent risk state file")
    args = parser.parse_args()

    feed = MT5ReadOnlyFeed()
    try:
        account = feed.connect()
        equity = args.equity if args.equity is not None else account.get("equity", 0.0)
        state = RiskStateStore(args.risk_state).load(equity) if equity > 0 else None
        snapshot = feed.fetch_completed_bars(args.symbol, args.timeframe, args.bars)
        candidate = generate_candidate(snapshot.bars, args.symbol, args.timeframe)
        decision = {
            "captured_at_utc": datetime.now(timezone.utc).isoformat(),
            "symbol": args.symbol,
            "timeframe": args.timeframe,
            "bars": len(snapshot.bars),
            "last_completed_bar_utc": snapshot.bars.iloc[-1]["timestamp"].isoformat(),
            "account_context": {k: v for k, v in account.items() if k not in {"server", "company"}},
            "status": "NO_TRADE",
            "reason": "NO_STRATEGY_CANDIDATE",
            "candidate": None,
            "risk": None,
            "risk_state": ({
                "peak_equity": state["peak_equity"],
                "prior_loss_streak": state["prior_loss_streak"],
            } if state is not None else None),
        }
        if candidate is not None:
            decision["candidate"] = candidate.__dict__
            if equity <= 0 or state is None:
                decision["reason"] = "ACCOUNT_EQUITY_UNAVAILABLE"
            else:
                risk = evaluate_candidate(
                    candidate, equity=equity, peak_equity=state["peak_equity"],
                    prior_loss_streak=state["prior_loss_streak"],
                )
                decision["risk"] = risk
                decision["status"] = "NO_TRADE"
                decision["reason"] = risk["reason"]
                if risk["risk_pass"]:
                    contract = feed.get_symbol_contract_info(args.symbol)
                    volume = calculate_volume_lots(
                        equity=equity,
                        risk_percent=risk["risk_percent"],
                        entry=candidate.entry,
                        stop_loss=candidate.stop_loss,
                        symbol_info=contract,
                    )
                    decision["volume_estimate"] = volume
                    decision["status"] = "CANDIDATE_REVIEW" if volume["valid"] else "NO_TRADE"
                    decision["reason"] = volume["reason"]
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(decision, default=str) + "\n")
        print(json.dumps(decision, indent=2, default=str))
        return 0
    finally:
        feed.close()


if __name__ == "__main__":
    raise SystemExit(main())
