# GitHub Release Source Archive Compatibility Audit — 2026-12-11

## Scope and provenance

- Repository: `refaey11/AI-Trading-Assistant-Workspace`
- Release tag: `workspace-v1`
- Audit workflow run: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48706231520
- Source-only artifact: `github-release-source-only-audit` (artifact ID `16484087254`)
- Eight named release archives were downloaded directly from GitHub; SHA-256 hashes were recorded in the artifact.
- ZIP member inventories were inspected. CSV/CSV.GZ/Parquet/database/model payloads were skipped and not opened. No code was executed from the archives.

## Findings

| Package | Recovered source/docs | Compatibility result | Disposition |
|---|---|---|---|
| Murphy Refresh V1.2 | Refresh contract only | `CONFLICT` with runtime admission: the contract lists feature availability (including Volume and Dynamic MTF) but explicitly says availability is not rule evaluability and requires exact evaluators | Do not promote feature flags or change authorization |
| Murphy Evaluators V1.2 | Executable evaluator + contract for MURPHY_0021/0022/0023 | `ADAPTER_REQUIRED` for any future integration; 0021 requires existing volume_direction; 0022/0023 also require futures OI; OI scope is CME British Pound futures, not spot-FX OI | Preserve as a candidate source-backed evaluator; no runtime wiring in this audit |
| Nison Candle Confirmation V1 | Prototype README + pattern spec | `CONFLICT` with canonical Nison 44-rule semantics: engineering prototype with its own confirmation window and deterministic pattern definitions, not exact Nison criteria | Do not replace or merge into canonical Nison rules |
| Nison Context Engine V1 | Prototype README + context spec | `CONFLICT`: EMA, ATR, support/resistance and candle-quality thresholds are explicitly engineering filters, not canonical book thresholds | Do not use as canonical Nison confirmation |
| Market State Reader V1 | README + descriptive contract | `MISSING_SOURCE` for the producer implementation. Contract is market-reading-only; no source code recovered. CSV state datasets were skipped | Keep Market State/Volume unavailable until producer, provenance and payload QA are verified |
| Multi-Timeframe Reader V1 | README + contract | `CONFLICT` with current six-timeframe numeric Brain contract. This archive is H4/H1 only, research-only; H4 is aggregated from H1; M15 is explicitly not fabricated from H1. No producer code recovered | Not a replacement for the six-field Dynamic MTF producer; do not wire |
| Historical Context Memory V1 | Contract + README | `MISSING_SOURCE` for the producer implementation. Contract says context memory only and no outcomes attached | No memory producer recovered |
| Historical Outcome Memory V1 | README | `MISSING_SOURCE` for the producer implementation. README describes descriptive forward-return statistics (6/12/24/48 H1 bars), not a trade rule | No outcome-memory producer recovered |

## OOS quarantine correction

The first broad source/document whitelist also extracted small JSON runtime snapshots named `CURRENT_CONTEXT_MEMORY_READS.json`, `CURRENT_CONTEXT_OUTCOME_READS.json`, `LATEST_MARKET_READINGS.json`, and `LATEST_MTF_READINGS.json`. The context-memory snapshot contains 2025 timestamps. These files are now classified as runtime/data snapshots, quarantined, and excluded from development use. No values from those snapshots were used for tuning, calibration, source selection, decision generation, or integration.

The source-audit extractor has been tightened: JSON extraction is now limited to files whose names explicitly identify them as `CONTRACT`, `SPEC`, or `MANIFEST`; other runtime snapshot/readings JSON files are skipped. CSV and other market-data payloads remain unopened. This is a corrective audit control, not a claim that the first artifact was free of OOS timestamp metadata.

## Current integration decision

- Dynamic MTF remains `NOT_AUTHORIZED`.
- Volume remains `UNAVAILABLE`.
- Raw H1 remains `NOT_ADMITTED` until complete provenance and coverage are verified.
- MTF Reader V1 H4/H1 research contract cannot satisfy the current six-timeframe numeric contract.
- Murphy 0021/0022/0023 source may be reviewed separately through the canonical rule adapter; volume/OI availability and exact rule-level compatibility must be proven first.
- Nison prototypes remain research-only and do not replace the canonical 44-rule evidence.
- Similarity/Historical Memory remains evidence-only and must obey strict timestamp chronology.
- Canonical Risk minimum RR remains 3.0 with 1e-12 tolerance.

## Governance

No market-data payload was opened in this source-only pass. The accidentally surfaced OOS timestamp snapshot is quarantined and unused. No producer was wired, no official backtest was run, no broker connection or order execution was attempted, and no 2025 tuning occurred.
