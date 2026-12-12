# Adaptive Multi-Evidence Strategy V1 — Execution Checkpoint

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Base: bot/decision-brain-offline-event-runner-v1 @ 367717a695691e6edff37196b1cbd7d7a2f69af3
Current checkpoint: isolated research feature and pattern-candidate layer implemented; all-pair backtest not yet authorized.

## Delivered on this branch

1. Compatibility audit and research/benchmark plan.
2. Forensic addendum correcting source coverage and separating canonical 3R from candidate-evaluation 2R.
3. Seven-pair M1 source coverage inventory.
4. Historical GitHub artifact custody note (downloaded copy hash recorded; mixed-year payloads not opened).
5. Descriptive OHLC feature extractor:
   - EMA20/EMA50 trend context;
   - ATR14;
   - prior-only 20-bar support/resistance;
   - candle anatomy and engulfing descriptions;
   - source-consistent optional relative volume.
6. Isolated confirmed research pivot detector:
   - strict L=2/R=2 research defaults;
   - pivot available only after two right-side bars are closed;
   - equal-high/low plateaus are not tie-broken;
   - simultaneous high/low candidates are quarantined.
7. Isolated double-top/double-bottom candidate detector:
   - compares confirmed extrema with an ATR-normalized tolerance;
   - emits only after the second pivot is confirmed;
   - labels candidates FORMEd_AWAITING_NECKLINE_BREAK;
   - emits no trade direction or entry.
8. Dedicated GitHub Actions workflow for all isolated strategy contract tests.

## CI result

Dedicated workflow: Adaptive Multi-Evidence Strategy V1 Research Feature Tests
Run: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48935028242
Result: SUCCESS
Tests: 20 passed.

Tests cover point-in-time/no-lookahead behavior, warm-up, prior-only support/resistance, OHLC validation, closed bars, missing and mixed-source volume, engulfing descriptions, confirmed pivots, plateau ambiguity, dual-pivot quarantine, double-top confirmation timing, and no pattern inference without ATR.

## Source coverage checkpoint

- Four major pairs (EURUSD, GBPUSD, USDJPY, USDCAD) have year-specific HistData MT M1 ZIPs located in Dropbox for every year 2016-2024 at metadata level.
- USDCHF, AUDUSD and NZDUSD were not found in Dropbox search; HistData's official documentation lists all three as available pairs, so same-vendor acquisition is a viable next route.
- HistData states M1 OHLC bars are Bid-based, bar-based volume is not usable, timestamps are EST without DST, and its free data is not certified. These are vendor-declared caveats, not independent authentication.
- The 36 year-specific M1 ZIP payloads have not yet been downloaded and SHA-pinned in this strategy branch. No 2025/2026 market payload was opened.
- Existing GBPUSD aggregation reconciliation remains preserved; no existing aggregation or engine was rebuilt.

## Risk contract checkpoint

Two distinct policies remain unchanged:
- Canonical Decision Brain / governed runtime: minimum 3R.
- Frozen Candidate Evaluation: 0.75 ATR stop / 2R target.
Candidate 2R evidence is not canonical 3R proof.

## Remaining blockers before performance testing

1. Download and SHA-pin the 36 year-specific 2016-2024 M1 ZIPs already found in Dropbox, then run a symbol/year-generalized source intake audit.
2. Acquire same-source 2016-2024 M1 data for USDCHF, AUDUSD and NZDUSD.
3. Validate actual HistData file layout, time coverage, gaps, OHLC integrity, timestamp policy and any volume column without assigning it trading-volume meaning.
4. Validate source price quality against an independent broker/vendor sample.
5. Extend the research pattern library beyond double tops/bottoms with finite, objective definitions; do not map research pivots into legacy MTF fields.
6. Add regime classification and setup-family candidate logic only after definitions are frozen.
7. Implement a point-in-time cost-aware backtester on admitted 2016-2024 data.
8. Run ablations, pair-level and regime-level diagnostics, walk-forward and multiple-testing controls.
9. Keep 2025 fully locked and unused for tuning, calibration, feature/threshold selection or model selection.

## Non-actions

No existing Decision Brain, Murphy, Nison, TIZ, Similarity, MTF, Risk, execution or market-data producer was modified. No PR was merged. No live execution was enabled. No profitability claim is made.
