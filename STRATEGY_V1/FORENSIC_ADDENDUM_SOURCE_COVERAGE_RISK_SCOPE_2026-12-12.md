# Adaptive Multi-Evidence Strategy V1 — Forensic Addendum: Source Coverage & Risk Scope

Date: 2026-12-12
Branch: strategy/adaptive-multi-evidence-v1-audit
Disposition: PRELIMINARY AUDIT CORRECTION — NO RUNTIME OR SOURCE-DATA CHANGES

## 1. Important corrections to the initial V1 audit

This addendum supersedes two overly broad statements in the initial strategy audit:

1. Historical source evidence is not limited to the existence of five-symbol output archives. A GitHub-only source-recovery audit on branch `audit/historical-source-manifest-recovery-2026-11-25` identified an actual retained GitHub Actions artifact containing GBPUSD MTF annual payloads for 2016-2024, plus Nison and partial Murphy evidence. This source bundle is available for recovery, but does not solve all admission gaps.
2. The 2R and 3R risk scopes are not a single unresolved contradiction. The repository has two intentionally separate policies:
   - Canonical Decision Brain / governed runtime: minimum 3R.
   - Frozen Candidate Evaluation / historical candidate replay and Gate 3C single-event: 0.75 ATR stop / 2R target.
   Preserve both as distinct contracts. Do not promote 2R evaluation evidence as proof of canonical 3R acceptance, and do not change the canonical 3R threshold.

## 2. Historical evidence artifact (2016-2024 only)

Existing forensic report: `AUDITS/HISTORICAL_SOURCE_MANIFEST_RECOVERY_AUDIT_2026-11-25.md` on commit `c2370a8746e61736735aa7759d946352eac3c8ec`.

Identified GitHub Actions artifact:
- Workflow run: 35806971916
- Run name: Governed 78-Rule Development Backtest, run #9
- Source commit: 333795a0a135317619af69fd11f191db595e86a7
- Artifact name: governed-78-rule-development-backtest
- Artifact ID: 10728885030
- Size: 150,865,980 bytes
- Reported retention expiry: 2026-12-22
- Run: https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/35806971916

The prior report opened only MTF annual payloads 2016-2024, Murphy evidence CSV and Nison evidence CSV. It did not open H1 or Market State payloads because those source files include 2025. This restriction remains in force. Do not open mixed-year ZIPs or any 2025-containing member.

### Established 2016-2024 evidence facts from the prior forensic report

- MTF: 671,601 rows across nine annual files; all seven serialized Brain MTF field names exist; 2,512 blanks across higher-timeframe regime fields; all timestamps are timezone-naive; producer semantics and score formula remain unresolved.
- Murphy: 87,225 rows but only 7 distinct rule IDs represented (0021, 0022, 0023, 0025, 0026, 0028, 0029), not 34. 27 expected Murphy IDs are missing from this historical evidence artifact. Timestamps are mixed naive and offset-aware.
- Nison: 2,428,448 rows across all 44 rule IDs; timestamps offset-aware.
- The earlier 78-rule replay failed because Murphy evidence was 7/34 and the legacy MTF loader rejected the wide source schema. A later loader revision had unsafe behavior (timestamp assumptions, imputation of missing fields to zero, and replacement of source score); it must not be used as a validated repair.
- The source bundle did not contain the two full historical context/outcome memory CSVs pinned by the later manifest; small fixtures are not substitutes.

This evidence does not authorize a full governed backtest or a profitability claim.

## 3. Dropbox source inventory for the seven requested major pairs

A metadata-only search was performed for H1 master ZIPs. No archive contents were opened.

| Pair | H1 2016-2025 master found? | Exact path | Bytes | Dropbox revision | Disposition |
|---|---|---|---:|---|---|
| EURUSD | Yes | /EURUSD_H1_2016_2025_MASTER.zip | 777,729 | 016596f90247c9300000003796dcfe3 | Mixed-year; do not open under 2025 lock |
| GBPUSD | Yes | /GBPUSD_H1_2016_2025_MASTER.zip | 805,818 | 016596f8f2a096b00000003796dcfe3 | Mixed-year; do not open under 2025 lock |
| USDJPY | Yes | /USDJPY_H1_2016_2025_MASTER.zip | 806,878 | 016596f90cd070500000003796dcfe3 | Mixed-year; do not open under 2025 lock |
| USDCAD | Yes | /USDCAD_H1_2016_2025_MASTER.zip | 790,198 | 016596f8f8fa81500000003796dcfe3 | Mixed-year; do not open under 2025 lock |
| USDCHF | No exact H1 master located | — | — | — | Source acquisition required |
| AUDUSD | No exact H1 master located | — | — | — | Source acquisition required |
| NZDUSD | No exact H1 master located | — | — | — | Source acquisition required |

Searches for USDCHF/AUDUSD/NZDUSD H1 masters and M1 2016 source files returned no matches in the connected Dropbox search at audit time. This is a search result, not proof that no file exists anywhere in the user's storage.

GBPUSD M1 year-specific HistData ZIPs have a separate structural intake contract for 2016-2024. The intake gate does not authenticate provider identity, source clock/timezone, per-bar availability, or immutable native bar identity. Do not assume that its structural PASS is production data admission.

### Consequence

The requested seven-pair research universe is not currently data-ready on the verified inventory. The four H1 archives found are mixed 2016-2025 objects and must remain unopened until a separately supplied 2016-2024-only source or a pre-existing segregated development artifact is located. The three remaining pairs need source acquisition. Do not silently substitute other symbols or use XAUUSD as a major-pair substitute.

## 4. MTF and feature producer status

The canonical GBPUSD MTF 2016-2024 artifact contains the seven serialized fields, but exact formulas, input semantics, timestamp policy, warm-up, missing behavior and as-of alignment are not recovered. Existing MTF join adapters and lineage validators are consumers/validators, not semantic feature producers.

A separate MTF V2 structure consumer prototype exists, but consumes already-confirmed pivots. It does not implement the pivot detector and emits descriptive events only. Pivot detector parameters and lifecycle contract remain open. Do not connect this prototype to legacy MTF fields or the Decision Brain.

Existing GBPUSD M1-to-six-timeframe OHLC aggregation reconciliation for 2016-2024 is already reported as 100% matching. Preserve it; do not rebuild it.

## 5. Risk policy reconciliation (closed as a scope distinction)

| Policy | Stop/target | Authority | Correct interpretation |
|---|---|---|---|
| Canonical Decision Brain / governed runtime | Minimum 3R; canonical stop bounds and risk gates | RUNTIME/RISK_ENGINE_INTEGRATION_V1 | Final non-overridable production-style risk gate |
| Frozen Candidate Evaluation | 0.75 ATR stop / 2R target | OOS_2025/frozen_candidate_risk_profile_v1.py and historical candidate replay | Separate candidate research/evaluation geometry only |

The canonical Risk Engine remains unchanged at 3R. The candidate 2R path remains separately labelled. Gate 3C integration PASS is not proof that canonical 3R risk passed; it may validate the envelope/bridge while the Brain correctly returns NO_TRADE.

A separate existing audit reports a V5.4 candidate evaluator regression: its local override omits the frozen 5% drawdown circuit breaker. This is outside the new strategy module and must be tracked as a separate remediation. Do not edit it from this branch.

## 6. Additional historical governance gap

The project knowledge allowlist and runtime routing scope may include 34 Murphy rules, but the recovered historical Murphy evidence bundle contains only seven IDs. Do not state or assume that all 34 have complete historical source-backed evidence. New strategy research must expose per-rule availability and keep unavailable evidence as unavailable; it must not synthesize missing history.

## 7. What can safely proceed now

Allowed:
- finish the seven-pair metadata/source inventory;
- recover and preserve the expiring GitHub artifact without opening 2025 payloads;
- acquire or locate clean 2016-2024-only data for all seven pairs;
- define a new, isolated OHLC-only feature research contract with explicit point-in-time semantics;
- test feature definitions on synthetic fixtures and 2016-2024-only admitted data after provenance gates;
- compare regime-conditioned trend, breakout/retest, range-rejection and reversal families with ablations and realistic costs.

Blocked:
- opening mixed-year archives or any 2025 payload;
- claiming all-seven-pair coverage;
- claiming recovered MTF producer semantics;
- using missing volume as zero or global volume;
- treating tick volume as consolidated FX volume;
- promoting candidate 2R evidence as canonical 3R;
- changing existing engines, risk, runtime, Murphy/Nison/TIZ/Similarity semantics;
- live execution or profitability claims.

## 8. Next concrete gates

1. Preserve artifact 10728885030 before its reported 2026-12-22 expiry; only inspect files explicitly segregated to 2016-2024.
2. Complete a per-symbol data manifest with exact year coverage, source, revision, hash, timestamp/clock semantics, bid/ask/spread and volume provenance.
3. Obtain 2016-2024-only sources for USDCHF, AUDUSD and NZDUSD, and safe 2016-2024-only slices for the four mixed-year master pairs.
4. Keep legacy MTF fields quarantined until the original producer or authoritative formula/clock contract is recovered.
5. Build the new strategy as an isolated research candidate using source-backed OHLC features, not a replacement for Murphy/Nison/Decision Brain.
6. Run 2016-2024 experiments only after admission; 2025 remains completely untouched.

No market payload containing 2025 was opened by this addendum. No runtime, risk, source-data, knowledge, or execution file was changed.
