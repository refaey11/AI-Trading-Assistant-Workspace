# Development Backtest — Compatibility Blockers

Date: 2026-12-08
Scope: Existing Decision Brain development workflow, CircleCI acquisition path, and canonical runner.

## Current disposition

**BLOCKED — PREFLIGHT ONLY.** This does not authorize a full backtest.

## Correct runner identification

- The GitHub Actions workflow previously called `BACKTEST/DEV_BACKTEST_RUNNER_V1.py` with an invalid `--context` argument. That file is a legacy diagnostic runner: it labels its output `DIAGNOSTIC_NOT_OFFICIAL`, sets `costs_applied=false`, and sets `official_claim_allowed=false`. It is not the canonical governed runner.
- The CircleCI governed path calls `BACKTEST/GOVERNED_CANONICAL_RUNNER_V3.py` through `BACKTEST/CIRCLECI_RUN_GOVERNED_BACKTEST.py`. The wrapper's arguments match the canonical runner CLI; it does not use the legacy `--context` flag.
- The canonical runner reads the H1 file first and then filters timestamps to 2016-2024. Therefore its input must already be an independently bounded 2016-2024-only source. Filtering after reading a combined 2016-2025 source is prohibited.

## Verified blockers

1. **H1 source boundary:** A direct Dropbox listing of `/New 8` and a title search for `GBPUSD_H1` found only the combined `GBPUSD_H1_2016_2025_MASTER.zip` H1 archives; no independent 2016-2024 H1 file was found. The previously inspected Exness candidate covers March 2017-December 2024 only and does not provide complete 2016-2024 coverage. No independently verified 2016-2024-only H1 source has been located.
2. **Other mixed-scope source bundles:** The existing MTF and Historical Context/Outcome packages are not proven to be development-only. Existing audits identify 2025-containing or multi-year packages. The source acquisition script downloads and extracts these archives; that is not permitted while their OOS content has not been isolated.
3. **Market State provenance:** The configured Market State file has not been proven to be 2016-2024-only with a source manifest suitable for the governed runner.
4. **Similarity/Retrieval boundary:** The canonical runner records directory-level metadata snapshots for Similarity and Retrieval; it does not parse them into direction. Their exact development-only artifact provenance still needs validation. The legacy runner's shadow/hard-coded retrieval fields must not be mistaken for genuine component consumption.
5. **Legacy GitHub workflow mismatch:** The old GitHub Actions workflow called the diagnostic V1 runner and passed `--context`, while the canonical runner requires `--market`, `--mtf`, `--historical-context`, `--historical-outcome`, `--similarity`, and `--retrieval`. The old workflow is now disabled as a backtest path.

## Safe remediation in this PR

- Change the old GitHub Actions workflow to manual **PREFLIGHT ONLY**; remove automatic push-to-main execution and all mixed H1 download logic.
- Add a hard stop at the beginning of `CIRCLECI_ACQUIRE_GOVERNED_SOURCES.py`, before any Dropbox download or archive extraction, until a project-reviewed development-only source manifest is available.
- Preserve the canonical CircleCI wrapper/runner V3 unchanged; their CLI contract is already aligned.
- Add static tests for the 2025 lock, the CircleCI acquisition hard stop, canonical runner CLI compatibility, and the diagnostic-only legacy runner.
- Record the exact source and compatibility blockers.

## Reopening criteria

The governed path may be re-enabled only after:
- a separately sourced, provenance-backed H1 dataset covering 2016-2024 only is available;
- a project-reviewed source manifest proves each downloaded H1, Market State, MTF, Murphy, Nison, Historical Context and Historical Outcome artifact is 2016-2024-only;
- no mixed 2025-containing archives are downloaded or extracted;
- symbol, timestamp/timezone, schema, as-of, and MTF six-timeframe contracts pass;
- Similarity/Retrieval evidence-only boundaries are verified;
- the canonical runner's execution/risk/cost and output contracts are accepted by the project governance gate.

2025 remains locked OOS. No Decision Brain direction semantics, book rules, TIZ boundary, allowlist, or canonical Risk rules are changed by this remediation.
