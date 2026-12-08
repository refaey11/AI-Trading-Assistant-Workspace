# Operational Trading Bot V1 — Read-only Research Runtime

This is an isolated implementation track. It does not replace the canonical Decision Brain and does not place orders.

## First deliverable
- Connect to a locally running MetaTrader 5 terminal using the official Python package.
- Read only completed OHLC bars and account/terminal metadata.
- Validate timestamps, duplicate bars, OHLC integrity, spread fields and symbol availability.
- Export only governed 2016–2024 historical MT5 bars; reject any 2025 range or 2025 CSV in the research backtest.
- Generate experimental signal candidates from a separately labelled baseline strategy.
- Pass every candidate through the existing canonical Risk Engine (minimum RR 3.0, drawdown breaker and loss-streak risk scaling).
- Estimate broker-valid MT5 lots from live account equity and symbol tick/volume metadata; this is a review estimate only, not an order.
- Record decisions as JSONL for audit.
- No order_send, no position modification, no live or demo execution.

## Candidate strategy status
The initial EMA trend + prior-range breakout rules are a **research hypothesis only**, not an approved production strategy and not evidence of profitability. Its parameters are frozen for the first research run; do not tune on 2025. Only 2016–2024 may be used for development, with chronological walk-forward and realistic costs. 2025 remains locked OOS under project governance.

## Runtime
Python 3.11+ on Windows, MetaTrader 5 terminal installed and logged in to an Exness demo account for connection testing. Keep credentials in the local terminal; do not commit credentials or account identifiers.

## Setup
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r BOT_V1/requirements.txt
python -m pip install -e BOT_V1
```

## Read-only smoke test
```powershell
python -m bot_v1.cli --symbol EURUSD --timeframe H1 --bars 500 --output reports/latest.jsonl
```

The command reads market data and writes local decisions only. It never submits an order.

## Historical research data and backtest
```powershell
python -m bot_v1.export_cli --symbol EURUSD --timeframe H1 --from-utc 2016-01-01T00:00:00Z --to-utc 2024-12-31T23:59:00Z --output data/EURUSD_H1_2016_2024.csv
python -m bot_v1.backtest_cli --csv data/EURUSD_H1_2016_2024.csv --symbol EURUSD --timeframe H1 --round-trip-cost-price 0.00020 --output reports/EURUSD_H1_research.json
```
The cost argument is a **price-unit equivalent**, not automatically the Exness spread/commission. It must be calibrated from the actual symbol contract and broker fee schedule before interpreting performance. The backtest enters on the next bar open and resolves same-bar stop/target ambiguity against the strategy.

## Annual walk-forward (frozen rules)
```powershell
python -m bot_v1.walk_forward_cli --csv data/EURUSD_H1_2016_2024.csv --symbol EURUSD --timeframe H1 --round-trip-cost-price 0.00020 --first-test-year 2018 --last-test-year 2024 --output reports/EURUSD_H1_walk_forward.json
```
This is an expanding-history evaluation: each calendar test year uses prior bars for indicator warm-up, while candidate entries are gated to that test year. Strategy parameters are not optimized. Each annual fold resets to the same starting equity; annual returns are not compounded. The report is research-only and cannot prove profitability without verified broker costs, source QA, adequate trade counts, and independent review.

## Safety
- The package intentionally contains no MT5 order submission API.
- Broker lot sizing fails closed when tick value/size or volume constraints are unavailable.
- Local risk high-water mark is persisted in `state/risk_state.json`; closed-trade loss-streak updates are not automatic until a trade-monitor/ledger is implemented.
- Missing/stale/invalid data => NO_TRADE.
- Risk rejection => NO_TRADE.
- The canonical Risk Engine remains authoritative; no alternate RR or sizing logic is introduced.
- This branch must pass tests and compatibility review before any merge.
