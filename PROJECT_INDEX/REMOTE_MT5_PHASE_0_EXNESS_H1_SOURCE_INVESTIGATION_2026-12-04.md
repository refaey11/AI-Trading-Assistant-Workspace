# Phase 0 — Exness H1 Source Investigation (2026-12-04)

**Status:** INVESTIGATION ONLY — no source approved, no data downloaded, no backtest run.
**Governing phase:** Phase 0 — remains BLOCKED.
**Development scope:** 2016–2024 only. 2025 remains locked and was not accessed.

## 1. Dropbox search

Searched Dropbox for:
- `Exness GBPUSD H1 2016 2024`
- `GBPUSD H1 2016 2024`
- `GBPUSD historical data Exness`
- `MetaTrader 5 GBPUSD H1 historical data export`

No matching file was returned. This is evidence only about the searches performed, not proof that no such file exists anywhere in Dropbox.

## 2. Verified Exness-published guidance

Exness Insights describes MT5 historical data access through **View → Symbols**, selecting the instrument and timeframe, then Download:
https://insights.exness.com/ar/trading-basics/forex-data-download/

Exness also publishes a Tick History page describing historical bid/ask tick archives and states that the data is indicative:
https://www.exness.global/tick-history/

The Exness Help Center explains that historical tick downloads are selected by instrument and period, with monthly/annual archive behavior:
https://get.exness.help/hc/en-us/articles/360021547851-Tick-history

These sources establish that Exness offers historical-data access routes. They do **not** prove that a complete, gap-free GBPUSD H1 file covering 2016-01-01 through 2024-12-31 can be obtained from the user's exact MT5 server/account type, nor do they prove matching symbol naming, server clock, candle boundaries, or historical bid/ask construction.

## 3. Unverified API lead — do not use

Search surfaced `https://www.exness-api.com/reference/get-candle-history`, whose documentation claims an endpoint for historical candles and says H1+ has full available history. However, this documentation is hosted on `exness-api.com`, not an Exness-owned domain verified in this audit. Its API overview also documents order-placement and account-trading endpoints. No official Exness ownership, authorization relationship, production endpoint, or permission to use it was established.

**Disposition:** UNVERIFIED THIRD-PARTY DOCUMENTATION. Do not send credentials, tokens, account IDs, or requests to it; do not integrate it; do not treat its claimed history coverage as evidence.

Reference reviewed:
https://www.exness-api.com/reference/get-candle-history
https://www.exness-api.com/reference/public-trader-api

## 4. Data-source decision

| Candidate | Current disposition | Reason |
|---|---|---|
| Existing combined H1 2016–2025 ZIP | REJECTED for development ingestion | The current workflow downloads/unpacks it and the runner parses the CSV before year filtering. |
| Exness MT5 View → Symbols download | FIRST-PARTY CANDIDATE / NOT VERIFIED | Official Exness-published instructions exist; exact 2016–2024 coverage and source-clock properties remain untested. |
| Exness Tick History | FIRST-PARTY RAW-TICK CANDIDATE / NOT H1 SUBSTITUTE | Official archive exists, but converting ticks into H1 bars would require a separately specified and verified bid/ask, timezone, session, and aggregation contract. |
| Dukascopy | EXTERNAL CANDIDATE / NOT APPROVED | Different provider; cannot silently replace Exness or existing governed source. |
| `exness-api.com` candle endpoint | UNVERIFIED / DO NOT USE | Ownership and authorization not established. |

## 5. Next controlled validation

The next permitted source-validation activity is to obtain a bounded sample from the user's Exness-connected MT5 terminal using the documented Symbols download flow, without touching the combined 2016–2025 archive.

Before any project ingestion, record:
1. Exact broker server and account type (no passwords or tokens in chat or repository).
2. Exact GBPUSD symbol name as shown by MT5, including suffix.
3. Exported timeframe and exact first/last timestamps.
4. Raw file SHA-256, file size, row count, and column schema.
5. Duplicate, missing, out-of-order, malformed, and OHLC-consistency checks.
6. Timestamp timezone/UTC offset and H1 candle-open boundary evidence.
7. Explicit confirmation that the file contains only 2016–2024 and no 2025 rows.

A small sample can validate schema and clock conventions, but cannot prove complete historical coverage. Full coverage must be verified before use.

## 6. Phase 0 gate

**Phase 0 remains BLOCKED. Phase 1 is NOT AUTHORIZED.** No code path was changed, no data file was downloaded or opened, no backtest was run, and no PR was merged by this investigation.

2025 OOS remains locked.
