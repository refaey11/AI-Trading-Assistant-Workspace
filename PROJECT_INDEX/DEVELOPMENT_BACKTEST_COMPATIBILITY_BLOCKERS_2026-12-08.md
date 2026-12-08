# Development Backtest — Compatibility Blockers

Date: 2026-12-08
Scope: Existing Decision Brain development workflow and runner only.

## Current disposition

**BLOCKED — PREFLIGHT ONLY.** This document does not authorize a full backtest.

## Verified blockers

1. **H1 source boundary:** The known Dropbox H1 archive is a combined 2016-2025 source. The previously inspected Exness candidate covers March 2017-December 2024 only and does not provide complete 2016-2024 coverage. No independently verified 2016-2024-only H1 source has been located. The combined archive must not be downloaded, extracted, opened, or filtered after download.
2. **Workflow/runner CLI mismatch:** The former workflow passed `--context`, but the runner requires `--market`, `--mtf`, `--historical-context`, `--historical-outcome`, `--similarity`, and `--retrieval` in addition to H1/Murphy/Nison/output. These are not interchangeable arguments.
3. **Missing verified input bundle:** The workflow did not acquire a verified MTF source and Historical Context/Outcome inputs for the development period. The existing six-timeframe MTF gate and memory boundaries must be reused; no placeholder files or synthetic evidence may be created.
4. **Similarity/Retrieval not truly consumed:** The runner accepts Similarity/Retrieval paths, but its implementation does not load those files as evidence. It computes a shadow lookup from Historical Context and emits hard-coded retrieval metadata. Do not claim those components are connected.
5. **Runner is diagnostic, not an accepted official backtest:** It writes `DIAGNOSTIC_NOT_OFFICIAL`, declares `costs_applied=false` and `official_claim_allowed=false`, and uses an execution convention that must be reconciled with the authoritative frozen execution/cost contract before use.

## Safe action taken

- The official workflow is now manual-only and preflight-only.
- It no longer downloads the combined H1 archive.
- It no longer auto-runs on pushes to main.
- It does not invoke the current diagnostic runner.
- A dedicated static test suite guards these boundaries.

## Reopening criteria

The full workflow may be redesigned only after the project has:
- a separately sourced, provenance-backed H1 dataset covering 2016-2024 only;
- a source manifest and verified symbol/timezone/schema compatibility;
- real MTF, Murphy, Nison, Market State, Historical Context and Historical Outcome inputs with exact provenance and as-of validation;
- a compatibility-proven Similarity/Retrieval handling contract;
- an official runner whose execution, costs, risk, and validation outputs match the frozen project contracts;
- passing tests for all source and runtime boundaries.

2025 remains locked OOS. No Decision Brain direction semantics, book rules, TIZ boundary, allowlist, or canonical Risk rules are changed by this remediation.
