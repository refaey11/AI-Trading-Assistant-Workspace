# Decision Brain Integration Root-Cause Audit and Remediation Plan — 2026-12-08

## Scope and method

Reviewed the PR #155 head, canonical runner, Decision Brain V1, handoff, knowledge-alignment gate, Market State adapter, six-timeframe MTF contracts/resolvers, MTF/volume audit records, and GitHub Actions job details. This is a source/code compatibility audit only. No market data was downloaded or read, no 2025 data was accessed, no backtest was run, and no trading action was taken.

## Executive finding

The project is not missing the entire MTF or volume design. Existing contracts, adapters, resolver code, and historical audit evidence are present. The blocking issue is incomplete, unproven wiring from source artifacts into the canonical event pipeline, plus missing source files in the repository for reproducible execution.

The prior statement that the Dynamic MTF resolver itself was absent was inaccurate. The resolver exists at `compatibility/dynamic_mtf_runtime_resolver_v1.py`; the canonical runner simply does not call it.

## Verified findings

### 1. Dynamic MTF: component exists; event-level integration is missing

Existing code:
- `compatibility/dynamic_mtf_runtime_resolver_v1.py` — resolves macro/context/setup/confirmation/execution roles from per-timeframe evidence.
- `compatibility/dynamic_mtf_binding_adapter_v1.py` — validates explicit role assignments against the six supported timeframes.
- `compatibility/test_dynamic_mtf_runtime_resolver_v1.py` and `tests/compatibility/test_dynamic_mtf_binding_adapter_v1.py` — standalone contract tests.
- `RUNTIME/DECISION_RUNTIME_V1/mtf_brain_input_join_v1.py` — strict as-of join for the seven serialized Brain MTF fields.

Current gap in `BACKTEST/GOVERNED_CANONICAL_RUNNER_V3.py`:
- It joins seven numeric MTF fields but does not construct the resolver's per-timeframe evidence input.
- It never calls `resolve_mtf_event` or `bind_dynamic_mtf`.
- It hardcodes Dynamic MTF to `NOT_EVALUABLE` and appends a permanent no-trade reason.

Why a direct one-line connection is unsafe:
- The resolver requires event-level evidence such as `context_complete`, `structure_complete`, `setup_complete`, `confirmation_complete`, `contradicted`, and `risk_feasible`.
- The seven Brain MTF numeric fields alone do not prove those facts. Deriving them from trend scores or inventing thresholds would create unauthorized strategy logic.
- The recovered selection-policy file is explicitly DRAFT and must not be used for numeric tuning.

Remediation:
1. Recover the authoritative Dynamic MTF binding contract and examples into versioned, reviewable GitHub source artifacts (not only audit summaries).
2. Recover the exact producer output schema that supplies the resolver's event-level evidence booleans and timestamp/closed-bar provenance.
3. Add a narrow adapter that maps only fields explicitly present in that producer contract into `timeframe_evidence`.
4. Call the existing resolver once per canonical event; serialize status, role assignments, alignment, reasons, and evidence trace.
5. Require resolver status PASS and alignment ALIGNED as separate permission conditions. A resolver may successfully resolve roles while reporting CONFLICTED alignment; that must never be interpreted as trade permission.
6. Add runtime tests for missing timeframe, stale/future evidence, contradiction, incomplete setup, risk infeasibility, and valid resolution. Do not add weights or thresholds.

### 2. Volume: historical source evidence exists for 2020–2024; source artifacts are absent from GitHub

Existing audit records:
- `AUDITS/GBPUSD_VOLUME_SOURCE_AUDIT_2020_2024_2026-08-22.md`
- `AUDITS/GBPUSD_VOLUME_SOURCE_EXHAUSTIVE_SEARCH_2026-08-22.md`
- `audits/evidence/MARKET_STATE_VOLUME_LINEAGE_COMPATIBILITY_2026-08-21.md`
- `AUDITS/MARKET_MTF_STANDALONE_COMPATIBILITY_AUDIT_2026-08-22.md`

These records identify an M1/TitanFX-derived GBPUSD volume source for 2020–2024 and derived M5/M15/M30/H1/H4/D1 evidence. They also state that pre-2020 volume is not confirmed and the uploaded 2025 HistData volume is all zero and unusable as volume evidence.

Repository tree inspection at this PR head found audit documents and adapters, but no `mtf_test2` source files or M5/M15/M30/H1/H4/D1 volume datasets. Thus the historical audit is evidence that a source was previously inspected, not a reproducible source currently available to this GitHub workflow.

Current runner/adapter gap:
- `brain_row()` hardcodes `volume_available=False` and writes zero-valued per-timeframe volume-regime placeholders.
- Decision Brain V1 correctly ignores volume-regime values when `volume_available=False`, but then emits a no-trade reason for unavailable volume.
- `normalize_market_state()` looks for an optional `volume` key to set `volume_evaluable`; the canonical runner's required Market State field set does not require `volume`, and it does not join the separate M1/TitanFX-derived volume source before normalization.
- Therefore the current runner cannot propagate the audited 2020–2024 source-backed volume into the Brain.

Remediation:
1. Recover the exact existing volume producer files and producer contract into GitHub or a governed, immutable CI input location, with source lineage and SHA-256.
2. Audit timestamp meaning, completed-bar semantics, aggregation counts, timeframe mapping, missing/zero distinction, and as-of/no-lookahead behavior.
3. Add a narrow volume join to the Market State/MTF event path using the existing producer fields only; do not rebuild the volume engine.
4. Set `volume_available=True` only when the joined source is present, non-null, correctly aligned, and provenance-approved. Keep unavailable distinct from numeric zero.
5. Keep pre-2020 volume NOT_EVALUABLE unless a separately verified source is recovered. Do not use 2025 zero-volume HistData as a substitute or tune anything on 2025.
6. Add tests proving missing source => unavailable, real zero => zero only when source explicitly reports a valid zero, and no future/incomplete bar can be joined.

### 3. Market State: contract adapter exists; source/runtime lineage is not fully reproducible

Existing adapter:
- `compatibility/market_state_contract_adapter_v1.py`

The audit `AUDITS/MARKET_MTF_STANDALONE_COMPATIBILITY_AUDIT_2026-08-22.md` says historical Market State datasets were inspected, but the recovered archive did not contain an executable Market State Reader runtime. The canonical runner validates a frozen row contract and normalizes rows, but it does not reconstruct the original reader.

Remediation:
- Recover the authoritative Market State producer schema and the reviewed 2016–2024 output files.
- Keep the adapter as a boundary normalizer only.
- Connect the governed volume source through the verified volume contract before treating volume as available.
- Add tests against real, redacted representative producer rows and explicit missing-volume rows.

### 4. Point-in-time freshness is not fully enforced by the canonical runner

The canonical runner uses backward `merge_asof` joins. This prevents future rows from being selected, but the join currently has no per-source freshness tolerance or explicit source-bar-close/availability contract. A very old state can therefore be carried forward indefinitely.

Remediation:
- Recover the source contracts' actual publication/close timestamps and maximum-validity rules.
- Apply source-specific age checks only when those rules are documented. Do not invent a generic number of minutes.
- Emit source age and freshness status per event; stale evidence becomes NOT_EVALUABLE and blocks permission.
- Add tests for exact-close, valid prior-close, stale, and future-source cases.

### 5. Time/Session Context is not established

The repository audit records report that no authoritative standalone Time/Session Context contract/runtime was recovered. Do not invent session boundaries, broker-day rules, DST handling, or session weights.

Remediation:
- Keep Time/Session optional/NOT_EVALUABLE until an authoritative source contract is recovered or project governance explicitly removes it as a required dependency.
- If recovered, audit broker timezone, DST, session boundaries, holidays, and timestamp alignment before integration.

### 6. Test coverage currently proves compatibility more than runtime behavior

The latest PR #155 head has successful GitHub Actions jobs, including static OOS/CLI gates and compatibility tests. Those jobs do not execute the full canonical runner with the actual reviewed source bundle. Existing tests also inspect source text for some runner protections rather than exercising complete event-level outputs.

Remediation:
1. Preserve the current static tests.
2. Add small synthetic fixtures strictly inside 2016–2024 for adapter and event-pipeline contract tests; these fixtures test mechanics, not market performance.
3. Add an end-to-end runtime test using reviewed, hash-pinned development-only source files.
4. Assert event counts, source-age status, MTF roles, Nison semantics, volume availability, Risk gate outputs, abstention reasons, and deterministic manifests.
5. Only after that runtime gate passes, run the official 2016–2024 backtest with independently verified full-period H1 and every required source manifest.

## Priority order

- **P0 — Preserve safety:** keep PR #155 draft/unmerged; keep the 2025 OOS lock; no live trading; no source acquisition from mixed-scope archives.
- **P1 — Restore reproducible source inputs:** put the reviewed 2016–2024 H1, six-timeframe MTF, Market State, Murphy, Nison, historical context/outcome, and 2020–2024 volume artifacts under GitHub-governed source control or an immutable hash-pinned input mechanism. Do not commit secrets or broker credentials.
- **P2 — Wire existing components:** Dynamic MTF event adapter/resolver and volume-to-Market-State join, without rebuilding modules or changing book/risk semantics.
- **P3 — Runtime verification:** freshness/no-lookahead, event-level E2E, fail-closed tests, deterministic outputs.
- **P4 — Official development backtest:** only after complete 2016–2024 coverage and provenance review. 2025 remains untouched until the separately governed final OOS evaluation.

## Current project disposition

- Dynamic MTF contract/resolver code: PRESENT; canonical event integration: NOT CONNECTED.
- Six-timeframe MTF historical evidence: documented in audits; raw source data is NOT PRESENT in this GitHub tree.
- 2020–2024 volume source: documented as previously inspected; raw source data is NOT PRESENT in this GitHub tree.
- Market State adapter: PRESENT; original reader runtime and reproducible source bundle: NOT FULLY ESTABLISHED.
- Time/Session: NOT ESTABLISHED.
- Canonical runner: guarded and fail-closed, but not end-to-end runtime verified.
- Official 2016–2024 backtest: BLOCKED.
- 2025 OOS: LOCKED; not used, read, tuned, or calibrated in this audit.

## Acceptance criteria for the next implementation PR

- No new MTF, Market State, or Volume engine is created.
- Every integration field is mapped from an authoritative producer contract.
- Every joined source has hash, lineage, timestamp semantics, and freshness status.
- Missing, stale, future, contradictory, or unverified evidence yields NOT_EVALUABLE/NO_TRADE.
- Dynamic MTF PASS is not confused with directional alignment or final trade permission.
- Volume unavailable is never represented as market zero.
- Decision Brain, Murphy/Nison book semantics, TIZ metadata-only boundary, Similarity evidence-only role, and canonical Risk constants remain unchanged.
- GitHub Actions runs real unit/runtime tests, not only text assertions.
- PR remains unmerged until project governance review.
