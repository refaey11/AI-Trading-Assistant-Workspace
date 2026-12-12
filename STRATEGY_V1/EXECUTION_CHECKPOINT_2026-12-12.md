# Adaptive Multi-Evidence Strategy V1 — Execution Checkpoint

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Base: bot/decision-brain-offline-event-runner-v1 @ 367717a695691e6edff37196b1cbd7d7a2f69af3
Current checkpoint: research-only feature layer implemented; all-pair backtest not yet authorized.

## Delivered on this branch

1. Compatibility audit:
   - STRATEGY_V1/COMPATIBILITY_AUDIT_2026-12-12.md
2. Research and benchmark plan:
   - STRATEGY_V1/RESEARCH_AND_BENCHMARK_PLAN_2026-12-12.md
3. Forensic correction of source coverage and risk-policy scope:
   - STRATEGY_V1/FORENSIC_ADDENDUM_SOURCE_COVERAGE_RISK_SCOPE_2026-12-12.md
4. Seven-pair M1 source inventory:
   - STRATEGY_V1/M1_SOURCE_COVERAGE_DISCOVERY_2026-12-12.md
5. Historical artifact custody record:
   - STRATEGY_V1/SOURCE_ARTIFACT_CUSTODY_NOTE_2026-12-12.md
6. Isolated descriptive OHLC feature extractor:
   - STRATEGY_V1/adaptive_multi_evidence_features_v1.py
7. Feature contract tests:
   - STRATEGY_V1/test_adaptive_multi_evidence_features_v1.py
8. Isolated CI workflow:
   - .github/workflows/adaptive-multi-evidence-v1-tests.yml

## CI result

Dedicated workflow: Adaptive Multi-Evidence Strategy V1 Research Feature Tests
Run: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48934942463
Result: SUCCESS
Tests: 13 passed.

The tests cover empty input, warm-up boundary, prior-only support/resistance, future-data non-leakage, source-consistent volume baselines, missing volume handling, engulfing description, opaque timestamp preservation, closed-bar admission, contiguous indexing, OHLC integrity, and quarantine status for unavailable legacy MTF/chart-pattern contracts.

## What the new feature module does

- Computes EMA20/EMA50 trend context, ATR14, prior-20-bar support/resistance zones and normalized distances.
- Emits candle anatomy and bullish/bearish engulfing descriptions.
- Computes relative volume only if the current and all 20 preceding bars have non-missing values from the same declared volume source.
- Does not infer timezone, UTC, or bar availability.
- Does not generate trade direction, entry, stop, target, sizing, or execution.
- Leaves volume unavailable when absent or feed-inconsistent.
- Leaves chart-pattern detection blocked pending a separate, explicitly versioned research pivot/pattern contract.
- Quarantines legacy MTF fields until their original producer semantics are proven.

## Source coverage checkpoint

- Four major pairs (EURUSD, GBPUSD, USDJPY, USDCAD) have year-specific HistData MT M1 ZIPs located in Dropbox for every year 2016-2024 at metadata level.
- USDCHF, AUDUSD and NZDUSD were not found in Dropbox search; HistData's official documentation lists all three as available pairs, so same-vendor acquisition is a viable next route.
- HistData states M1 OHLC bars are Bid-based, has no usable volume in bar-based data, timestamps are EST without DST, and its free data is not certified. These are vendor-declared source caveats, not independent authentication.
- No M1 ZIP payloads were opened in this discovery. No 2025/2026 payload was opened.
- The prior GBPUSD aggregation reconciliation remains preserved; no existing aggregation or engine was rebuilt.

## Risk contract checkpoint

The risk audit resolved the apparent 2R/3R conflict as two separate policies:
- Canonical Decision Brain / governed runtime remains minimum 3R.
- Frozen Candidate Evaluation remains 0.75 ATR stop / 2R target.
Neither policy was changed. Candidate 2R evidence is not canonical 3R proof.

## Remaining blockers before performance testing

1. Download and SHA-pin the 36 year-specific 2016-2024 M1 ZIPs already found in Dropbox, then run a symbol/year-generalized source intake audit.
2. Acquire same-source 2016-2024 M1 data for USDCHF, AUDUSD and NZDUSD.
3. Validate actual HistData file layout, time coverage, gaps, OHLC integrity, timestamp policy and any volume column without assigning it trading-volume meaning.
4. Validate source price quality against an independent broker/vendor sample.
5. Complete independent research pivot and chart-pattern definitions, with confirmed-at timestamps and no lookahead.
6. Add regime classification and setup-family candidate logic only after definitions are frozen.
7. Implement a point-in-time cost-aware backtester on admitted 2016-2024 data.
8. Run ablations, pair-level and regime-level diagnostics, walk-forward and multiple-testing controls.
9. Keep 2025 fully locked and unused for tuning, calibration, feature/threshold selection or model selection.

## Non-actions

No existing Decision Brain, Murphy, Nison, TIZ, Similarity, MTF, Risk, execution or market-data producer was modified. No PR was merged. No live execution was enabled. No profitability claim is made.
