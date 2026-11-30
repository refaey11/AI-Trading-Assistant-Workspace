# MT5 Read-Only Monitor Bootstrap (Demo guarded)

**Status:** bootstrap prototype; not a Decision Brain integration and not an execution bot.

## Purpose
Connect to a locally running MT5 Desktop terminal through the official Python package, verify account metadata clearly indicates Demo/trial, and print the latest tick plus closed bars. This first step is read-only.

## Windows setup
1. Install Python 3.10+ (64-bit) and MT5 Desktop.
2. Open MT5 Desktop and log in to your Demo account yourself. Never paste passwords into this repository/chat.
3. In PowerShell, from this folder:
   `py -m venv .venv`
   `..venv\Scripts\Activate.ps1`
   `python -m pip install --upgrade pip`
   `pip install MetaTrader5`
4. Run:
   `python mt5_readonly_monitor.py --symbol EURUSD --timeframe M5 --bars 10`
5. Stop with Ctrl+C.

## Fail-closed account check
The monitor refuses to run unless server/company metadata contains `demo` or `trial`. This is a simple safeguard, not definitive broker-account authentication; manually verify Demo status in MT5.

## Scope
- Read-only tick and closed-bar polling.
- No BUY/SELL, order send, modify, close, trading permissions, or automatic risk sizing.
- No UTC/broker-time conversion for the project's raw MQL5 capture files; this script uses timestamps returned by the MT5 Python integration and prints them in UTC.
- No decision generation, signals, or production Brain invocation.
- Prototype has not yet been run on the user's Windows PC or terminal.

## Next integration gates
1. Verify actual Windows/MT5 install and read-only data.
2. Test symbol naming, timestamp semantics, disconnect behavior and stale data.
3. Compatibility audit before linking data envelopes to the existing Brain.
4. Keep execution disabled until setup/risk/broker contracts and separately approved Demo execution tests are complete.
