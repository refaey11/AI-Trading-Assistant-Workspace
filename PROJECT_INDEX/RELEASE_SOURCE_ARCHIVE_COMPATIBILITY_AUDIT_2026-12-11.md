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


## Original GBPUSD Rule Evaluator V2 workspace recovery — 2026-12-11

A second, broader GitHub-only recovery pass found the three original split archive assets in release `workspace-v1`. Each part SHA-256 matched the GitHub Release API digest. The parts reconstructed to 597,678,846 bytes and a readable ZIP central directory with 241 members. A source-only pass extracted 36 code/contract/document files. Market CSV/Parquet/GZ payloads, binary models, and runtime snapshots were not extracted.

Recovery workflow: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48706653199
Artifact ID: `16482854976`

### Dynamic MTF — corrected source status

- `DYNAMIC_MTF_BINDING_CONTRACT_V1.json` is recovered with status `SPECIFICATION_AND_INTEGRATION_CONTRACT`. It defines macro/context/setup/confirmation/execution roles, dynamic selection inputs, higher-timeframe-first handling, visible conflicts, and `NOT_EVALUABLE` when evidence is missing. MTF assigns roles and does not generate BUY/SELL.
- `DYNAMIC_TIMEFRAME_SELECTION_POLICY_V1_DRAFT.json` is explicitly DRAFT and has no frozen numerical scores, thresholds, or weights.
- The development branch already contains `compatibility/dynamic_mtf_binding_adapter_v1.py`, `compatibility/dynamic_mtf_runtime_resolver_v1.py`, and tests. This is not a missing-engine problem; the remaining issue is canonical integration and source/event admission.
- Compatibility gap: the binding contract prefers Monthly/Weekly for macro context, while the currently declared native runtime set is M5/M15/M30/H1/H4/D1. The resolver/adapter must not silently claim Monthly/Weekly context from a lower timeframe. The resolver also consumes upstream completeness/risk booleans and does not itself validate source manifest, hash, freshness, or as-of timestamps.
- The existing six-timeframe MTF Alignment data family is separately documented in prior evidence, but the source producer/encoding and per-event lineage still need to satisfy the active numeric Brain contract and no-lookahead gates.
- Disposition: `CONTRACT_RECOVERED / RESOLVER_EXISTS / CANONICAL_RUNTIME_NOT_AUTHORIZED`. Do not rebuild the contract or resolver; complete the compatibility and real-event admission gates.

### Volume — corrected source status

- `VOLUME_CONFIRMATION_V2_BUILD_CONTRACT_V2.json` describes a derived output for 2020–2024 only, sourced from the GBPUSD M1 TitanFX lineage, aggregating M1 volume into M5/M15/M30/H1/H4/D1. It derives `previous_volume`, `volume_direction`, `volume_change_available`, and `volume_ratio_to_previous`; UP/DOWN is only a descriptive comparison with the preceding completed bar, with no added threshold. It is not centralized-exchange volume.
- Six timeframe-specific 2020–2024 output CSVs exist in the original archive. Their data are being QA-streamed under an explicit six-file allowlist; no raw rows are persisted to the audit artifact.
- The separate `VOLUME_CONFIRMATION_INTEGRATION_CONTRACT_V1` expects Market State fields `volume`, `volume_ratio`, and `volume_state`, while Volume V2 exposes `volume`, `previous_volume`, `volume_direction`, `volume_change_available`, `volume_ratio_to_previous`, `m1_count`, and `source_timeframe`. This is a field/semantic adapter boundary, not a safe direct rename.
- The existing Market State datasets are documented as containing zero/blank volume, while the upstream V2 source has nonzero volume in the 2020–2024 window. The exact producer Python implementation is not present in the recovered archive source set.
- The first bounded QA pass found positive volume in the valid 2020–2024 rows, no duplicate/out-of-order timestamps, and timezone-naive timestamps. A single out-of-window row per timeframe is excluded from the 2020–2024 QA counts. Until its position and the timestamp timezone contract are resolved, this remains `SOURCE_FOUND / QA_ONLY / NOT_ADMITTED`.
- Pre-2020 volume remains unavailable. No 2025 volume was used.

### Murphy evaluator — no duplicate integration

The recovered workspace archive contains Murphy 0021–0023 evaluator source and contracts, but the development branch already contains the same evaluator family and evidence bridge. Existing audit `audits/MURPHY_0021_0023_CANONICAL_INTEGRATION_GATE_V1_2026-08-15.md` states that canonical adapter integration remains OPEN and production freeze was not granted. Do not duplicate the evaluator or bypass its bridge contract. 0021 requires the upstream `volume_direction`; 0022/0023 additionally require CME British Pound futures OI, not spot-FX OI.

### Gate 3C decision

The recovery corrects the earlier broad claim that MTF and Volume sources were wholly missing:
- Dynamic MTF binding contract: FOUND.
- Dynamic MTF resolver/adapter: ALREADY PRESENT in the workspace.
- Six-timeframe historical feature source: FOUND in the separately audited MTF Alignment data family.
- Volume V2 2020–2024 output data: FOUND.
- Volume producer code and Market State propagation adapter: NOT FOUND / NOT ADMITTED.
- Runtime source freshness/as-of provenance and canonical role integration: NOT CLOSED.

Gate 3C remains blocked until these existing components are reconciled and a fully sourced historical event passes the canonical Brain, Nison, Risk 3R, MTF, and volume gates. No real event was run in this recovery pass.


### Volume V2 bounded QA result — corrected 2020–2024 disposition

Workflow: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48707087843  
QA artifact: `16484360604`

The six allowlisted Volume V2 files were streamed for timestamp/volume QA. No raw rows were saved to the artifact and no out-of-window volume values were read.

| Timeframe | 2020–2024 positive-volume rows | Zero/negative in-window rows | Duplicate / out-of-order | Timezone metadata |
|---|---:|---:|---:|---|
| M5 | 373,465 | 0 | 0 / 0 | Missing on all rows |
| M15 | 124,764 | 0 | 0 / 0 | Missing on all rows |
| M30 | 62,513 | 0 | 0 / 0 | Missing on all rows |
| H1 | 31,385 | 0 | 0 / 0 | Missing on all rows |
| H4 | 8,039 | 0 | 0 / 0 | Missing on all rows |
| D1 | 1,554 | 0 | 0 / 0 | Missing on all rows |

Each file also contains one timestamp outside the declared 2020–2024 window. The audit read only the timestamp needed to classify that row as post-window; it skipped the row before reading its volume/OHLC values. That row is quarantined. The contract says `2025_used=false`, so the presence of the post-window timestamp is a contract/output mismatch requiring clean regeneration or a governed exclusion record.

The in-window rows have positive volume, no duplicate timestamps, and no out-of-order timestamps. However, timestamps are timezone-naive for every in-window row, and the archive contains no executable Volume producer Python source. Therefore these outputs are **SOURCE FOUND / DEVELOPMENT QA EVIDENCE ONLY / NOT ADMITTED** until the timestamp timezone and the mapping from `volume_ratio_to_previous` / `volume_direction` to Market State `volume_ratio` / `volume_state` are explicitly reconciled. The zero/negative distinction is preserved; no missing value is converted to zero or to directional evidence.


### Six-timeframe MTF Alignment annual source gate — initial result

The GitHub release asset `MTF_ALIGNMENT_GBPUSD_V1.zip` was downloaded with its SHA-256 verified. Only the nine annual members explicitly named 2016–2024 were opened; 2025/2026 members were not opened.

Workflow: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48707335499

The existing canonical `BACKTEST/mtf_source_contract_gate_v1.py` was run against all nine annual files. Result: **0/9 PASS; 9/9 BLOCKED** at `M15_trend_regime` because the required numeric source field contains missing/non-numeric values. No categorical mapping, imputation, or default was applied.

This resolves an ambiguity in earlier schema-only audits: the six-timeframe column family exists, but the serialized annual data does not currently satisfy the active numeric Brain contract. The exact missing-value counts across all seven required fields are being diagnosed separately; until then, Dynamic MTF remains `NOT_ADMITTED` and Gate 3C must not run a real event.


### MTF warm-up exclusion diagnostic — 2026-12-11

Workflow: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/48707606862  
Artifact ID: `16484234289`

The diagnostic confirmed that **all missing required MTF values are confined to a leading warm-up prefix** in each of the nine 2016–2024 annual files. There are zero incomplete rows after the first complete row. No value was imputed or rewritten.

| Year | Total rows | Leading warm-up rows excluded | Complete rows | Complete-row canonical gate |
|---|---:|---:|---:|---|
| 2016 | 74,677 | 84 | 74,593 | PASS |
| 2017 | 74,478 | 264 | 74,214 | PASS |
| 2018 | 74,696 | 84 | 74,612 | PASS |
| 2019 | 74,530 | 83 | 74,447 | PASS |
| 2020 | 74,826 | 288 | 74,538 | PASS |
| 2021 | 74,806 | 288 | 74,518 | PASS |
| 2022 | 74,511 | 288 | 74,223 | PASS |
| 2023 | 74,252 | 288 | 73,964 | PASS |
| 2024 | 74,825 | 288 | 74,537 | PASS |

Interpretation: the annual files are structurally usable **only after a governed leading-warmup exclusion**. The original strict whole-file gate still reports BLOCKED because it rejects any NaN in the file. A production adapter must encode the proven policy explicitly: exclude only the leading rows until all seven required numeric fields are finite; fail closed if any required field becomes missing later; never impute or default. This QA does not yet authorize Dynamic MTF because role mapping, source freshness/as-of, and canonical Brain wiring remain open.
