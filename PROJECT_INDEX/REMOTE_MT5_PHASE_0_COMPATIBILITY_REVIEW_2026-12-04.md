# Phase 0 — Baseline Recovery and Compatibility Review

**Review date:** 2026-12-04  
**Mode:** PROJECT_AUDIT / controlled compatibility review  
**Status:** BLOCKED — Phase 0 remains the only active phase  
**Repository:** `refaey11/AI-Trading-Assistant-Workspace`  
**Development base:** `current-stack-dev-backtest-2016-2024-v3`  
**Audited base SHA:** `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`  
**Product code changed by this review:** No Decision Brain, book evaluator, MTF, or Risk source changed. Narrow corrections were made only in the unmerged `remote_platform` contract/learning PR branches.  
**Runtime / MT5 / VPS tests:** NOT_RUN  
**2025 market data:** NOT opened or used in this review.

> This is a source-and-CI audit. It is not a deployment, MT5 connection, broker, or runtime acceptance report.

## 1. Source recovery and authority

- The newest AI Trading Assistant handoff found in the connected personal Library during this review is dated **2026-08-31**. Earlier handoffs are also present (2026-08-12 and 2026-08-16).
- No newer Library copy of the Master Knowledge Base or a current `DO_NOT_TOUCH` / governance handoff was recovered by the searches performed.
- GitHub PR #149 contains the remote Exness/MT5 master brief and initial compatibility audit dated 2026-12-04, based on development base SHA `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`.
- The current development branch and its exact HEAD were not advanced or modified by this review.

**Authority gap:** the August Library handoff is too old to establish all current Decision Brain freeze states. Treat current GitHub source/contracts and the user's explicit project boundaries as current evidence, but keep the missing newest Master KB / governance handoff as a Phase 0 blocker. Do not rebuild or modify the existing Brain based on the old handoff.

## 2. Remote platform PR dependency chain

All four PRs remain open, Draft, and unmerged. No merge was performed.

| PR | Base → head | Current finding |
|---|---|---|
| #150 | development base → `feature/remote-platform-contracts-v1-2026-12-04` | Contract foundation. Latest code correction for recursive audit-metadata secret rejection was committed; latest reported contract/risk CI is green. |
| #151 | #150 branch → `feature/remote-platform-health-api-v1-2026-12-04` | Health-only API. Earlier tests passed, but its recorded base SHA predates the latest #150 head; mergeability must be refreshed and tests rerun against the updated stack. |
| #152 | #151 branch → `feature/remote-platform-learning-governance-v1-2026-12-04` | Learning governance. OOS timestamp/split gaps were corrected in code and tests; one CI run exposed an existing test fixture whose outcome window crossed into 2025. The fixture was moved fully inside 2024, but a fresh green CI result for the corrected head is still required. |
| #153 | #152 branch → `feature/remote-platform-learning-store-v1-2026-12-04` | Append-only SQLite store. Its earlier tests passed, but its base is behind the latest #152 changes; rebase/synchronize and rerun CI before acceptance. |

Do not merge out of order. The correct order remains #150 → #151 → #152 → #153, only after each PR is reviewed and its latest head/base CI is green.

## 3. CI evidence inspected

### Previously successful checks

- PR #150: contract tests run **47225896866** succeeded; the latest post-correction run **47228945495** succeeded. Risk contract separation run **47228945493** succeeded.
- PR #151: API run **47226088605** and contract run **47226088573** succeeded on its earlier head/base.
- PR #152: earlier contract run **47226734136** and API run **47226734502** succeeded before the newly discovered boundary gaps were closed.
- PR #153: earlier API run **47226977382** and contract run **47226977477** succeeded before the latest #152 base changes.

### Corrected learning branch — CI failure and correction

A fresh CI run against the first OOS-guard correction failed with **1 failed, 30 passed**. The failing case was the default test fixture: a 2024-12-31 decision used a four-hour outcome window that crossed midnight into 2025. The new guard correctly rejected that record. The fixture was then moved to 2024-12-30 so its mature outcome remains inside 2024.

**Current corrected head:** `8d736d423a160e439278dfccda0e8ca8f944f266`  
**Fresh green CI for this exact corrected head:** NOT YET VERIFIED.

A successful earlier run must not be reused as proof for a later commit.

## 4. Compatibility findings

### 4.1 PR #150 — contracts V1

**Result:** COMPATIBLE WITH A NARROW SECURITY CORRECTION APPLIED; latest CI green.

- Strict Pydantic models, timezone-aware UTC admission, explicit NO_TRADE/abstention states, account/market snapshots, risk authorization, audit events, and alerts are appropriate as a schema foundation.
- Risk schema limits (minimum RR 3.0; risk cap 1.5%) match the inspected canonical Risk Engine constants. The contract validates a supplied authorization; it does not calculate risk or broker lots.
- **Finding corrected:** AuditEvent originally checked only top-level metadata keys, so a nested key such as `metadata.details.password` could bypass the secret-key check. The validator now recursively inspects nested dictionaries and lists, and tests cover nested password/token/account-number keys.
- This remains a schema package, not an auth system or a secure audit store. Deep immutability, retention, encryption-at-rest, and audit persistence remain later-phase concerns.

### 4.2 PR #151 — minimal health API

**Result:** COMPATIBLE ONLY AS AN INTERNAL HEALTH PROBE; NOT APPROVED FOR PUBLIC EXPOSURE.

- Only `GET /healthz` and `GET /api/v1/health` exist.
- Response explicitly reports `execution_enabled=false`.
- API docs/OpenAPI are disabled.
- No account, market, decision, credential, or order endpoints exist.
- No authentication exists yet. Do not expose this service publicly or deploy it on an internet-facing host before the security phase.

### 4.3 PR #152 — governed learning

**Result:** BLOCKED pending latest-head CI and review of the corrected OOS boundaries.

The first review found that the 2025 guard checked only `decision_at_utc.year`. A 2026 observation could therefore carry 2025 feature timestamps; a late-2024 trade could also carry an outcome window/label timestamp in 2025. Dataset train/validation split timestamps were not required to remain within the declared dataset range.

Corrections now:
- Reject 2025 in every learning observation timestamp (decision, features-as-of, outcome-window start/end, label availability).
- Require all training/validation observation timestamps to stay in 2016–2024.
- Require included candidate-learning years to be 2016–2024.
- Require train/validation split windows to remain inside the declared dataset interval and within 2016–2024.
- Add negative tests for 2025 feature timestamps, outcomes crossing into 2025, 2025 split endpoints, out-of-range splits, and out-of-scope included years.
- Correct the default test fixture so its outcome maturity stays within 2024.

The learning policy now states the latest authoritative TIZ boundary: **TIZ is optional audit metadata only**, and cannot block, allow, or alter decision/risk/execution eligibility. This matches `docs/TIZ_DECISION_AUTHORITY_CHANGE_2026-11-12.md`.

### 4.4 PR #153 — append-only observation store

**Result:** REUSE CANDIDATE; BLOCKED on synchronization with the corrected #152 base and fresh CI.

- SQLite store uses append-only SQL triggers, idempotency by decision_id, and a SHA-256 payload hash.
- Earlier tests cover persistence/reopen, exact retry, conflicting duplicate, SQL update/delete rejection, and type validation.
- It is not deployed, not exposed as a public API, and not connected to MT5.
- Its current PR branch is behind the corrected #152 base. Do not merge until synchronized and retested.

## 5. Existing platform candidates

| Candidate | Result | Evidence / boundary |
|---|---|---|
| PR #120 live Decision Runtime | CONFLICT / DO NOT PORT AS-IS | It is based on a different branch, not the current development base. Its runtime invokes `evaluate_tiz_gate` as a hard process gate and blocks when TIZ is not READY. The current authoritative 2026-11-12 decision makes TIZ optional metadata only. It also consumes externally supplied MTF values; it does not solve the missing authoritative MTF producer. It is signal-only and has no broker orders. |
| PR #146 MT5 read-only monitor | ADAPTER_REQUIRED / UNVERIFIED | No order APIs found. Demo guard relies on `demo`/`trial` substrings in server/company metadata, which is a heuristic, not authoritative account-mode proof. README says it has not been run on the user's terminal. A separate PR #147 audit records operator-reported Python monitor observations, but raw reproducible terminal artifacts are not attached to #146. |
| PR #147 MT5 raw capture audit | BLOCKED FOR TRUSTED UTC / CANONICAL MTF | Native MQL5 raw timestamps remain unverified against the Python API for all required cases; shift-1 capture is latest-bar sampling, not full missed-bar backfill; Market Watch iteration has no approved FX symbol allowlist; no Demo guard exists in the EA; host clock and six-timeframe boundary/restart evidence remain pending. |
| PR #148 MTF M1 intake gate | COMPATIBLE FOR STRUCTURAL QA ONLY | Strict isolated 2016–2024 annual GBPUSD M1 ZIP naming/member/row checks. It does not authenticate provider identity, UTC, availability, native IDs, or produce MTF/Brain features. Synthetic tests do not establish real archive authenticity. |

## 6. Existing canonical decision/risk boundaries checked

- `docs/TIZ_DECISION_AUTHORITY_CHANGE_2026-11-12.md` explicitly sets TIZ to optional metadata only. PR #120's hard gate conflicts with this.
- `RUNTIME/RISK_ENGINE_INTEGRATION_V1/risk_engine_integration_v1.py` confirms canonical minimum RR 3.0, tolerance 1e-12, maximum risk 1.5%, base risk 0.5%, reduced risk after two losses, stop range 0.5–4 ATR, and drawdown breaker. Generic `position_size` is not MT5 lots.
- Six-timeframe MTF numeric producer/formulas and trusted clock lineage remain unresolved. Do not infer the seven MTF fields or pass unverified timestamps into the canonical join.
- Murphy remains technical context/direction; Nison confirmation/contradiction only; Similarity evidence only; Risk hard gate; Decision Brain remains existing synthesis. TIZ has no decision authority.

## 7. Official development runner input-boundary conflict

The inspected development workflow downloads and unpacks `GBPUSD_H1_2016_2025_MASTER.zip`. The inspected `BACKTEST/DEV_BACKTEST_RUNNER_V1.py` reads the supplied CSV into a DataFrame and only then filters rows to 2016–2024. Therefore 2025 rows are parsed before exclusion.

This does **not** prove that 2025 was used for tuning; no backtest was run in this review. It does prove the current source path does not satisfy the stricter roadmap rule of never ingesting 2025 into the development runner. Before any governed development run, the runner must receive a source-isolated 2016–2024 file (or an approved source-level partition) so 2025 is not loaded into the development process. Any separate OOS evaluation policy must remain isolated and cannot feed tuning or promotion.

## 8. Phase 0 exit-gate status

| Requirement | Status |
|---|---|
| Recover latest authoritative Master KB / current handoff / DO_NOT_TOUCH | BLOCKED — newest Library handoff found is 2026-08-31; newer source not recovered |
| Verify #150–#153 dependency chain | PARTIAL — chain verified; #151/#153 require base synchronization |
| Inspect contracts, code, tests, and workflow evidence | PARTIAL — inspected; #152 fresh CI still required |
| Resolve security and OOS contract gaps found in the review | IN_PROGRESS — #150 corrected and green; #152 corrected but fresh CI not yet green |
| Reconcile TIZ authority | PASS — PR #120 marked conflict; learning policy corrected |
| Resolve development runner 2025 input boundary | BLOCKED — source-isolated 2016–2024 input required |
| Confirm no collision with existing MT5/MTF candidates | PARTIAL — candidates classified; MTF producer/clock remains blocked |
| User-facing status: present vs absent | PASS — no dashboard/auth/deployment/verified MT5 connection/order executor claimed |

**Phase 0 overall: BLOCKED / IN_PROGRESS.**  
**Phase 1 is NOT AUTHORIZED TO START.**

## 9. Next actions — remain in Phase 0

1. Obtain or identify the newest authoritative Master KB / governance handoff and protected-file list.
2. Get fresh green CI on corrected PR #152 head.
3. Synchronize PR #151 onto the latest #150 branch and PR #153 onto the latest #152 branch; rerun each PR's tests against the resulting merge refs.
4. Resolve the development runner's H1 source input so the 2016–2024 development process does not load 2025 rows.
5. Record the final exact branch/head/merge-ref hashes and complete the Phase 0 closeout report.

Do not start authentication, VPS installation, dashboard, MT5 integration, or execution while any Phase 0 blocker remains.


## 10. Continuation review — latest verified state (2026-12-04)

This section supersedes earlier provisional statements in Sections 1–3 and 8 wherever they conflict.

### 10.1 Recovered project checkpoint and authority reconciliation

- The newest project-specific Library handoff recovered is `AI_Trading_Assistant_MASTER_CHAT_BACKUP_2026-09-25.md` (Library file ID `file_000000000bcc8210a75f2618f935ee01`). It explicitly says GitHub is the source of truth, do not rebuild existing components, and 2025 is locked. Its referenced active branch `codex/governed-backtest-gate-v1` and PR #97 are stale relative to the December remote-platform work, so it is historical context rather than the current implementation state.
- Dropbox also contains `AI_TRADING_ASSISTANT_MASTER_CHECKPOINT_2026-09-02.md` and its index/final pointer. The checkpoint references `AI_Trading_Assistant_MASTER_KB_V1.zip`, but the actual archive was not recovered from Dropbox or directly from the current Library search; only references to its filename were found.
- GitHub development base contains `PROJECT_INDEX/DO_NOT_TOUCH.md` dated 2026-08-13 and `PROJECT_INDEX/MASTER_PROJECT_STATE_2026-08-19.md`. These are recoverable but historical: the former contains old active-chat restrictions, and the latter records an older 33/51 Murphy state. Preserve them; do not treat them as the current protected-file/authority list or let them override later December code and user-approved boundaries.
- The September 25 handoff describes older 0.75 ATR / 2R execution and TIZ process-gate semantics. These are superseded for current decisions by the development branch canonical Risk Engine (3R, tolerance 1e-12) and the 2026-11-12 TIZ metadata-only authority decision. Do not roll back current rules using the historical handoff.
- The 2026-09-02 checkpoint described TIZ as a process gate and recorded a 2R risk minimum. Those statements are superseded by later authoritative project decisions/source: `docs/TIZ_DECISION_AUTHORITY_CHANGE_2026-11-12.md` sets TIZ to optional metadata only, and the current development-branch canonical Risk Engine sets minimum RR = 3.0 with tolerance 1e-12. Do not use the old checkpoint to roll back current semantics.
- The recovered checkpoint remains useful for historical architecture and provenance context (Decision Brain protected; Murphy 34/Nison 44; MTF context only; Similarity/memory evidence only; 2025 OOS lock), but it is not a substitute for the missing current Master KB and protected-file list.

### 10.2 Dependency chain synchronized and verified

The stale stacked bases were reconciled using explicit two-parent merge commits, preserving each PR's original head as first parent and adding the latest dependency as second parent. No PR was merged.

| PR | Base SHA | Current head SHA | Merge commit / synchronization | Compare status |
|---|---|---|---|---|
| #150 | `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e` | `a7466eb9c983f3ec5a73532d75dcd2fe21396e89` | Contract branch with recursive metadata-key guard | ahead 12 / behind 0 |
| #151 | `a7466eb9c983f3ec5a73532d75dcd2fe21396e89` | `cfba94db4dc681b7e600993967a6b38a1cff8a77` | Merged #150 head into API stack | ahead 6 / behind 0 |
| #152 | `cfba94db4dc681b7e600993967a6b38a1cff8a77` | `f911105715e15ccc7e05685dc8d30160f0e8df00` | Merged #151 head into learning-governance stack | ahead 12 / behind 0 |
| #153 | `f911105715e15ccc7e05685dc8d30160f0e8df00` | `8ab972c23370858851bc5458c32b622c8736f216` | Merged #152 head into append-only store stack | ahead 5 / behind 0 |

All four PRs are still open, Draft, and unmerged. Latest PR metadata reports mergeable=true for #150–#153. The dependency order remains #150 → #151 → #152 → #153. Do not merge automatically.

### 10.3 Latest exact-head GitHub Actions evidence

All listed workflow runs are GitHub Actions and their `head_sha` matches the corresponding PR head. No CircleCI run was used as acceptance evidence.

| PR | GitHub Actions run | Result |
|---|---:|---|
| #150 | 47228945495 — Remote Platform Contracts V1 | PASS — 12 passed |
| #150 | 47228945493 — Risk Contract Separation Tests | PASS |
| #150 | 47228945461 — Current Stack Development Backtest 2016–2024 V5.4 | PASS (workflow result only; not a fresh local runtime validation) |
| #151 | 47229947279 — Remote Platform Contracts V1 | PASS — 15 passed |
| #151 | 47229947408 — Remote Platform API V1 | PASS — 15 passed |
| #152 | 47229972923 — Remote Platform Contracts V1 | PASS — 34 passed |
| #152 | 47229972439 — Remote Platform API V1 | PASS — 34 passed |
| #153 | 47229999008 — Remote Platform Contracts V1 | PASS — 36 passed |
| #153 | 47229998977 — Remote Platform API V1 | PASS — 36 passed |

The #152 and #153 pytest commands execute the complete `remote_platform/tests` directory, so the 2025 timestamp/split boundary tests and append-only store tests are included in the reported totals. This corrects the provisional interpretation in the earlier review that only API/contracts tests had run.

### 10.4 Exact source-boundary blocker — 2025 H1 ingestion

The full workflow source confirms the issue:

- `.github/workflows/development-decision-brain-backtest-2016-2024.yml` downloads `/New 8/GBPUSD_H1_2016_2025_MASTER.zip` and extracts `GBPUSD_H1_2016_2025_MASTER.csv`.
- `BACKTEST/DEV_BACKTEST_RUNNER_V1.py` calls `pd.read_csv` on the complete H1 file and only afterward filters timestamps to 2016–2024.
- Therefore 2025 rows are downloaded and parsed into the development process before exclusion. This violates the project's stricter no-read/no-ingest 2025 rule.
- This review did not run the workflow, download the H1 archive, open 2025 rows, or tune against 2025.
- Dropbox searches for `GBPUSD_H1_2016_2024`, `GBPUSD H1 2016-2024 historical CSV`, and related source names did not find a separate 2016–2024-only H1 archive. The only exact master archive located was the combined 2016–2025 ZIP.
- Do not edit around this by filtering after read, chunk filtering, or relabeling the combined file. The development workflow must consume a separately supplied and provenance-verified 2016–2024-only source. Until then, do not run the governed development backtest from this workflow.

### 10.5 Updated Phase 0 exit-gate status

| Requirement | Latest status |
|---|---|
| Recover current authoritative Master KB / current handoff / protected-file list | BLOCKED — 2026-09-02 checkpoint recovered; current Master KB and current protected-file list not recovered |
| Verify #150–#153 dependency chain | PASS — synchronized; all comparisons ahead/behind 0 |
| Latest exact-head GitHub Actions for #150–#153 | PASS — all listed required contract/API suites green |
| Recursive secret-metadata rejection | PASS — corrected on #150 and carried into #151–#153 |
| 2025 learning timestamp/split boundaries | PASS — corrected on #152; exact-head suites green on #152 and #153 |
| TIZ authority alignment | PASS — current metadata-only decision retained; legacy #120 remains incompatible |
| Development H1 source isolation from 2025 | BLOCKED — workflow downloads/parses combined 2016–2025 source; no separate 2016–2024 archive found |
| Trusted MT5 source clock and authoritative six-TF MTF producer | BLOCKED / ADAPTER_REQUIRED — PR #147/#148 evidence remains insufficient for trusted UTC and full producer lineage |
| No public unauthenticated API deployment | PASS — #151 remains health-only; no deployment/public exposure authorized |
| Runtime / VPS / broker / MT5 connection | NOT_RUN — no claim of working connection or order execution |

**Phase 0 overall remains BLOCKED. Phase 1 is NOT AUTHORIZED.**

## 11. Next actions — still Phase 0 only

1. User/project owner must provide or identify a provenance-verified H1 source that contains only 2016–2024. Do not use the combined 2016–2025 archive.
2. Recover the current Master Knowledge Base and current protected-file / DO_NOT_TOUCH list, or confirm their authoritative repository paths.
3. Complete the MT5 raw-capture clock and six-timeframe producer provenance audit without guessing timestamps or synthesizing MTF fields.
4. Re-run only approved 2016–2024 checks after source isolation is verified; preserve 2025 untouched.
5. Refresh the closeout report. Phase 0 can be marked PASS only after every blocker above is closed with exact SHA and GitHub Actions evidence.


## 12. MT5 / MTF candidate evidence — refreshed 2026-12-04

### PR #146 — read-only MT5 monitor

- Current head: `652d12e4fa1eefa9183f7f658b6337f9df747b14`; open, Draft, unmerged.
- GitHub Actions: run 46339069122 (V5.4 workflow) and 46339069130 (risk separation) completed successfully. These are repository CI checks, not terminal tests.
- Source contains no order/trade APIs in the reviewed monitor path. Its Demo guard accepts account metadata when server/company contains `demo` or `trial`; this is a heuristic, not broker-authenticated account-mode proof.
- The monitor interprets MT5 Python bar timestamps as UTC per MetaQuotes Python API semantics, but does not establish host clock synchronization, broker-specific raw MQL5 serialization equivalence, or full six-timeframe close-boundary behavior.
- Classification: **ADAPTER_REQUIRED / UNVERIFIED FOR PLATFORM ACCEPTANCE**. No verified user-PC/VPS runtime or broker connection is claimed.

### PR #147 — MT5 Raw Capture V1.3 source-clock audit

- Current head: `ef69af20137befeee7070df9fe782233145637ee`; open, Draft, unmerged.
- Audit confirms the native EA preserves raw numeric `MqlRates.time` and labels UTC status UNVERIFIED; shift-1 capture is intended to select the prior bar; no order APIs were found.
- Operator-supplied evidence supports three same-bar comparisons against Python UTC display labels: M15, M30, H1. M5, H4, D1 remain NOT COMPARED in the supplied excerpts.
- The three spot checks do not promote the native EA timestamp schema to trusted UTC. Host clock synchronization/uncertainty remains unproven.
- Code review found latest-bar-only capture (no missed-bar backfill), all-visible-Market-Watch symbol capture (no FX allowlist), no EA-enforced Demo guard, and no full quiet-feed/session-gap/restart proof.
- Classification: **REUSE CANDIDATE FOR RAW CAPTURE ONLY; CLOCK/SCHEMA ACCEPTANCE BLOCKED**.

### PR #148 — MTF M1 source intake gate

- Current head: `a2197e2ff18f3474c085011db898bf6e8f4a89ed`; open, Draft, unmerged.
- GitHub Actions run 47222483735 (MTF M1 Source Intake Gate V1 Tests) succeeded; run 47222483813 (TIZ Metadata-Only Compatibility) succeeded; run 47222483734 (Risk Contract Separation) succeeded.
- The intake tool enforces isolated annual 2016–2024 ZIP/member names, structural CSV format, timestamp ordering, numeric/OHLC validity, and archive SHA-256. It explicitly does not authenticate provider, broker/feed lineage, UTC/DST, availability, native bar IDs, or MTF producer formulas.
- It does not create six-timeframe Brain fields or canonical MTF join inputs.
- Classification: **COMPATIBLE FOR STRUCTURAL SOURCE QA ONLY; SOURCE AUTHENTICATION / CLOCK / MTF FEATURE PRODUCTION BLOCKED**.

These candidate PRs do not justify connecting raw MT5 data to the Decision Brain yet. Keep V1.3 isolated from the canonical MTF join and Decision Runtime until all source, clock, six-timeframe, Demo, and availability gates are evidenced.
