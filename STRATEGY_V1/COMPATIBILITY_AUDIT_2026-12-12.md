# Adaptive Multi-Evidence Strategy V1 — Compatibility Audit

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Base: bot/decision-brain-offline-event-runner-v1 @ 367717a695691e6edff37196b1cbd7d7a2f69af3
Status: PRELIMINARY — IMPLEMENTATION BLOCKED PENDING SOURCE/DATA PROVENANCE

## 1. Scope and governance

This is a documentation-only, read-only compatibility audit for a new research strategy layer covering the seven conventional major FX pairs:
EURUSD, GBPUSD, USDJPY, USDCHF, AUDUSD, USDCAD, NZDUSD.

No existing runtime, Decision Brain, Murphy, Nison, TIZ, Similarity, MTF, Risk, execution, or source-data files are modified by this audit.

Hard constraints:
- Development and strategy selection use 2016-2024 only.
- 2025 remains locked OOS: no tuning, calibration, threshold selection, feature selection, implementation selection, or optimization.
- Preserve the existing 34 Murphy routing scope and 44 Nison scope; do not reinterpret frozen knowledge.
- Murphy supplies technical context/direction evidence; Nison confirms or contradicts only.
- TIZ remains process/psychology metadata/gate only and cannot generate direction.
- Similarity and historical memory remain evidence only; neither may create direction or become the sole decision maker.
- Risk remains a non-overridable hard gate.
- No guessed feature formulas, thresholds, volume proxies, or missing-value defaults.
- No merge of PR #116 and no modification of its audit branch.

## 2. Repository state observed

- Audited repository: refaey11/AI-Trading-Assistant-Workspace.
- Active development branch observed: bot/decision-brain-offline-event-runner-v1.
- Observed HEAD: 367717a695691e6edff37196b1cbd7d7a2f69af3 (2026-12-12).
- Latest relevant GitHub Actions runs observed for this HEAD: Offline Event Runner V1, TIZ Metadata-Only Compatibility, and Overnight 0006-0007 Smoke Test completed successfully. A separate OpenAI audit workflow failed; it is not represented as a passing test.
- PR #116 remains open, Draft, and unmerged on audit/mtf-archive-producer-lineage. Keep it separate.
- New strategy work is isolated on this documentation-only branch.

## 3. Existing component compatibility

| Component | Existing evidence / role | V1 compatibility | Required handling |
|---|---|---|---|
| Decision Brain V1 | Recovered assessment layer; consumes market/MTF evidence | Compatible as downstream assessment boundary, not a strategy generator | Preserve semantics; new evidence adapter only after contract review |
| Murphy | 34-rule current routing/allowlist scope; technical context | Compatible as evidence source | Do not rewrite rule semantics or use rules as an ungoverned score |
| Nison | 44-rule frozen confirmation/contradiction layer | Compatible as confirmation | Never let Nison independently create direction |
| TIZ | Process/psychology layer | Compatible as metadata/process gate | No directional authority; do not synthesize READY/PASS |
| Similarity V2 | 57D historical-memory path | Not yet producer-compatible | Preserve separate schema; raw/current-query producer and preprocessing provenance unresolved |
| Similarity V3 | 71-feature path | Not yet producer-compatible | Keep separate from V2; v3_shared_builder.py not recovered |
| Market Structure / six-TF MTF | Existing output archives and adapters | Blocked for semantic feature generation | Original producers and exact encoding/score lineage unresolved; do not infer from CSVs |
| Market Data / Volume | GBPUSD M1 conversion verified; 2020-2024 derived volume evidence | Partial | Validate symbol-by-symbol source, timestamps, gaps, and volume semantics before use |
| Risk Engine | Canonical minimum RR 3.0 with 1e-12 boundary tolerance; stop range 0.5-4 ATR and risk/drawdown gates | Compatible as final hard gate, pending geometry reconciliation | Do not change Risk; proposed candidate geometry must satisfy canonical contract |
| Offline Event Runner | Orchestration only; no evidence/indicator/MTF/risk generation; blocks 2025 and dates outside 2016-2024 | Compatible for diagnostics and controlled event replay | Do not mistake it for a strategy engine or live execution bot |

## 4. Data and producer provenance findings

### Confirmed
- GBPUSD raw M1 to M5/M15/M30/H1/H4/D1 candle conversion reconciled 100% against existing outputs for 2016-2024, including OHLC, row counts, volume-availability flags, and available-volume sums. Do not rebuild this conversion.
- Existing Market Structure and MTF output archives were identified for EURUSD, GBPUSD, USDJPY, USDCAD, and XAUUSD.
- GBPUSD M5/M15/M30/H1/H4 derived volume for 2020-2024 is documented as M1_TitanFX_2020_2024 sourced.
- The repository tree at the audited HEAD contains governance/audit CSVs but does not contain a complete raw OHLCV history for all seven major FX pairs.

### Not confirmed / blockers
- No verified source-backed 2016-2024 raw dataset inventory was established for all seven major pairs.
- USDCHF, AUDUSD, and NZDUSD do not appear in the recovered five-symbol Market Structure/MTF archive inventory.
- XAUUSD is an additional instrument, not a substitute for a missing major FX pair.
- Equivalent tick-volume provenance for all seven pairs and all development years is not established.
- 2025 HistData volume is documented as zero/unavailable; do not treat it as genuine volume or synthesize a replacement.
- Original executable Market Structure producer (trend_regime, pivots, structure breaks/candle features) was not recovered.
- Exact six-timeframe MTF producer, numeric encoding, and mtf_trend_score formula were not recovered.
- Similarity V2 raw/current-query producer and preprocessing lineage remain unproven; Similarity V3 shared builder is missing.
- Existing adapters validate, normalize, or join outputs; they do not create the missing semantic source fields.

Until resolved, affected fields remain NOT_EVALUABLE / blocked. Do not run a governed strategy backtest using guessed MTF or Similarity inputs.

## 5. Risk contract conflict requiring explicit reconciliation

The canonical Risk Engine contract requires minimum RR = 3.0 (absolute floating-point tolerance 1e-12). A historical candidate baseline and a Gate 3C single-event record document 0.75 ATR stop / 2R target. A 2R target cannot pass the current canonical 3R gate.

This audit does not choose a replacement stop/target protocol and does not modify Risk. Before strategy integration, reconcile which already-authorized execution geometry applies to this new research strategy. Any candidate must be evaluated against the unchanged canonical Risk gate; no silent downgrade to 2R is permitted.

## 6. Strategy-feature integration boundary

Candidate evidence families for later research:
1. Trend and market structure.
2. Support/resistance and supply/demand zones.
3. Volume / tick-volume context with explicit source-availability metadata.
4. Price action and candlestick evidence.
5. Classical chart patterns.
6. Volatility and market-regime classification.

These are research families, not approved production features. Each feature must have:
- source and producer provenance;
- point-in-time/as-of semantics and no look-ahead;
- deterministic definition and explicit missing-data behavior;
- symbol/timeframe coverage and warm-up policy;
- independent ablation evidence on 2016-2024;
- incremental-value evidence after costs, not just standalone win rate.

Do not combine correlated evidence as if each item were independent confirmation. Market regime must determine which setup families are eligible; disagreement or missing required evidence must lead to REVIEW/NO_TRADE rather than fabricated certainty.

## 7. Compatibility audit disposition

Overall: PARTIAL / BLOCKED FOR STRATEGY BACKTEST AND RUNTIME INTEGRATION.

Safe work allowed now:
- documentation and inventory;
- source/data provenance recovery;
- external research and competitor/framework comparison;
- independent, isolated research specifications with no runtime wiring;
- read-only schema and contract tests.

Not allowed yet:
- modifying existing engines or runtime;
- generating substitute MTF/Similarity features;
- using 2025 for any selection or tuning;
- claiming all-major-pair readiness;
- connecting the new strategy to execution or live trading;
- claiming profitability or production readiness.

## 8. Next gates

1. Complete symbol-by-symbol raw OHLCV and volume provenance inventory for all seven major pairs, 2016-2024.
2. Recover or formally quarantine missing Market Structure/MTF and Similarity producers.
3. Reconcile the 2R candidate record with the canonical 3R Risk contract without changing either source.
4. Define an independent strategy research specification with testable, non-overlapping evidence roles.
5. Compare against established systematic trend, breakout, mean-reversion, and pattern approaches using comparable net-of-cost metrics and robust validation.
6. Only after the audit is closed, implement a separate strategy research module behind a new adapter; no existing engine changes without a new compatibility audit and explicit gate.

## 9. Audit references

- AUDITS/MTF_MARKET_STRUCTURE_SIMILARITY_PRODUCER_LINEAGE_RECOVERY_2026-11-15.md (PR #116 branch).
- BACKTEST/MTF_PROVENANCE_BLOCKER_2026-09-02.md.
- AUDITS/GBPUSD_VOLUME_SOURCE_AUDIT_2020_2024_2026-08-22.md.
- AUDITS/DECISION_BRAIN_INTEGRATION_COMPATIBILITY_AUDIT_2026-08-22.md.
- AUDITS/RISK_EXECUTION_CONTRACT_RECONCILIATION_2026-08-29.md.
- AUDITS/SL_TP_CANONICAL_GATE_2026-08-23.md.
- FREEZE/DECISION_BRAIN_PRE_OOS_FREEZE_MANIFEST_V1.json.
