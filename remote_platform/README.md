# Remote Trading Platform — Contracts V1

**Status:** Initial schema-only foundation. Not a trading service.

This package defines strict, versioned data contracts for the future remote Exness/MT5 platform. It intentionally contains no MT5 connection, broker credentials, HTTP API, dashboard, order endpoint, or order-send capability.

## Safety boundary
- Read-only data contracts only.
- Unknown MT5 source-clock semantics remain explicitly unverified; do not invent UTC timestamps.
- The canonical Risk Engine remains the only source of risk authorization. These models validate the shape of its result; they do not calculate risk or create signals.
- No live trading. No Demo order execution is implemented.
- Secrets, account numbers, passwords, tokens, and broker login details must never be included in these payloads.

## Contracts
- `AccountSnapshot`: broker account state without account number or credentials.
- `MarketSnapshot`: bid/ask and raw source-time provenance, with UTC fields admitted only when clock status is verified.
- `DecisionResult`: explicit signal, NO_TRADE, blocked, or not-evaluable state.
- `RiskAuthorization`: versioned canonical risk decision; authorized results must satisfy at least 3R.
- `AuditEvent` and `AlertEvent`: operational trace and alert envelopes.

## Local checks
Install scoped dependencies and run:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

Passing unit tests validate schema behavior only. They do not prove MT5 connectivity, broker correctness, security deployment, profitability, or execution readiness.
