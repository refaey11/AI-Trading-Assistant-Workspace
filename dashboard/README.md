# Decision Brain Dashboard MVP

Arabic, responsive, read-only dashboard for the existing AI Trading Assistant.

## Open locally

Open `dashboard/index.html` in a modern browser. No build step, server, npm install, or account credentials are required.

## Current features

- Overview of current governed component states.
- Browser-local CSV validation for OHLC/ OHLCV.
- Requires timezone-aware timestamps and checks 2016–2024 development scope, timestamp order/duplicates, as-of, numeric positive OHLC, and candle consistency.
- Marks Volume unavailable if the column is absent, invalid, or contains zero/non-positive values.
- Exports a JSON source-QA report.

The CSV remains in the browser; this page does not upload it or call an API.

## Explicit limitations

- This is a UI + local data-QA MVP, not a live Decision Brain runtime.
- No market quotes, Exness/MT5 connection, backend API, continuous monitoring, or push notifications.
- No BUY/SELL signal, entry, stop, target, lot size, or order is generated.
- The report is `SOURCE_QA_ONLY` at best and is never official-backtest eligible.
- Dynamic MTF remains blocked and Volume unavailable until the authoritative producer/source contract and data provenance pass compatibility review.
- 2025 remains locked OOS.

## Deploy

The repository includes `.github/workflows/deploy-readonly-dashboard.yml`. The repository owner must enable GitHub Pages with **Settings → Pages → Build and deployment → Source: GitHub Actions**. The current workflow attempt was blocked because Pages is not yet enabled and the GitHub integration cannot create the Pages site. After enabling it, rerun the failed `Deploy Read-only Dashboard` workflow.
