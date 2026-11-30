#!/usr/bin/env python3
"""Read-only MT5 monitor bootstrap. No trading/order APIs are used."""
from __future__ import annotations
import argparse
import time
from datetime import datetime, timezone
import MetaTrader5 as mt5

TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1, "M5": mt5.TIMEFRAME_M5, "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30, "H1": mt5.TIMEFRAME_H1, "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
}

def demo_guard(account):
    server = str(getattr(account, "server", "") or "").lower()
    company = str(getattr(account, "company", "") or "").lower()
    # Fail closed unless the account metadata clearly indicates a demo environment.
    if not any(token in server or token in company for token in ("demo", "trial")):
        raise RuntimeError("DEMO_GUARD: account metadata does not clearly identify a Demo server. Monitor stopped.")

def main():
    p = argparse.ArgumentParser(description="Read-only MetaTrader 5 market monitor")
    p.add_argument("--symbol", default="EURUSD")
    p.add_argument("--timeframe", choices=TIMEFRAMES, default="M5")
    p.add_argument("--bars", type=int, default=10)
    p.add_argument("--poll", type=float, default=5.0)
    args = p.parse_args()
    if args.bars < 1 or args.bars > 500 or args.poll < 1:
        p.error("bars must be 1..500 and poll must be >=1 second")
    if not mt5.initialize():
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        account = mt5.account_info()
        if account is None:
            raise RuntimeError(f"account_info unavailable: {mt5.last_error()}")
        demo_guard(account)
        if not mt5.symbol_select(args.symbol, True):
            raise RuntimeError(f"symbol_select failed for {args.symbol}: {mt5.last_error()}")
        print("READ-ONLY MONITOR | Demo metadata guard passed | Ctrl+C to stop")
        print(f"Server: {account.server} | Currency: {account.currency} | Balance: {account.balance}")
        while True:
            tick = mt5.symbol_info_tick(args.symbol)
            rates = mt5.copy_rates_from_pos(args.symbol, TIMEFRAMES[args.timeframe], 1, args.bars)
            if tick is None or rates is None:
                print(f"DATA_UNAVAILABLE | {mt5.last_error()}")
            else:
                print("\n" + "=" * 72)
                stamp = datetime.fromtimestamp(tick.time, timezone.utc).isoformat()
                print(f"{args.symbol} | tick UTC: {stamp} | bid={tick.bid} ask={tick.ask}")
                print(f"Closed {args.timeframe} bars (MT5 Python timestamps interpreted UTC):")
                for r in rates:
                    dt = datetime.fromtimestamp(int(r['time']), timezone.utc).isoformat()
                    print(f"{dt} O={r['open']} H={r['high']} L={r['low']} C={r['close']} tickvol={r['tick_volume']}")
            time.sleep(args.poll)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        mt5.shutdown()

if __name__ == "__main__":
    main()
