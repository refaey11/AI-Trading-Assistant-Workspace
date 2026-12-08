# Dynamic MTF and Volume Compatibility Audit — 2026-12-08

## Scope and authority
Read-only source/contract inspection was performed against PR #155 branch `test/workflow-oos-cli-compatibility-gates-v1`, head `f18a84fe1ebb180058a4e528a13755dd89a74b62`. This addendum corrects only the Dynamic MTF wiring statement in `DECISION_BRAIN_INTEGRATION_ROOT_CAUSE_AND_REMEDIATION_2026-12-08.md`; it does not supersede unrelated findings in that report.

No market data bundle was ingested, no backtest was run, no 2025 data was read, and no trading action was taken.

## 1. Dynamic MTF — wiring now exists; producer authority remains missing

### Verified implementation
- `compatibility/dynamic_mtf_event_input_adapter_v1.py` defines strict event-level fields: `event_timestamp`, `available_at`, `timeframe`, `context_complete`, `structure_complete`, `setup_complete`, `confirmation_complete`, `contradicted`, `risk_feasible`, and `alignment_state`.
- It rejects unsupported timeframes, duplicate event/timeframe rows, invalid booleans/states, and evidence whose `available_at` is later than the event timestamp. It uses exact-event lookup; it does not forward/backward-fill.
- `BACKTEST/GOVERNED_CANONICAL_RUNNER_V3.py` validates the optional Dynamic MTF source manifest before reading source rows, normalizes its records, calls the existing `resolve_mtf_event` for each canonical event, and records role selection, alignment, reasons, and trace.
- The runner separately blocks permission unless resolver status is PASS, alignment is ALIGNED, and the runtime authorization constant is enabled.
- `DYNAMIC_MTF_RUNTIME_AUTHORIZED = False` remains in force. Resolver output is evidence-only.
- The adapter tests cover explicit facts, exact-event behavior, future availability, duplicate timeframe, unsupported timeframe, invalid boolean, and invalid alignment state.

### Compatibility audit

| Boundary | Existing source | Consumer | Result | Evidence / action |
|---|---|---|---|---|
| Event-level field shape | Adapter-required producer fields listed above | `normalize_dynamic_mtf_records` | ADAPTER_REQUIRED | Adapter exists and validates shape; authoritative producer contract is still needed to prove these booleans' meanings and lineage |
| Event timestamp | Producer `event_timestamp` and `available_at` | Exact canonical H1 event timestamp | MISSING_SOURCE | No reviewed producer bundle or completed-bar/availability contract is present in this branch |
| Role resolution | Existing six-timeframe resolver | Canonical event loop | COMPATIBLE | Resolver is called; resolver PASS and ALIGNED remain separate conditions |
| Runtime permission | Governance authorization constant | Trade permission gate | CONFLICT | Runtime is deliberately unauthorized; do not flip the constant until the binding contract and producer evidence are independently reviewed |

### Exact artifacts required before authorization
1. The authoritative `DYNAMIC_MTF_BINDING_V1` JSON/contract, including version and role semantics.
2. The actual event-level producer implementation and a documented output schema for every boolean field.
3. A small reviewed 2016–2024 sample bundle with source lineage, SHA-256, timezone, completed-bar close/availability semantics, and no-lookahead evidence.
4. Tests using that reviewed producer output, including a resolver PASS with CONFLICTED alignment that must remain blocked.

The adapter's own field list is a consumer validation contract; it is not proof that an upstream producer computes those facts correctly. Do not derive the booleans from the seven numeric Brain MTF fields or introduce thresholds.

## 2. Volume — historical evidence exists; reproducible source and consumer contract are missing

### Verified historical evidence
The existing audit records identify GBPUSD M1/TitanFX-derived volume for 2020–2024 and derived M5/M15/M30/H1/H4/D1 data. The lineage evidence records fields including:
- `bar_close_timestamp`
- `volume`
- `m1_count`
- `previous_volume`
- `volume_direction`
- `volume_change_available`
- `volume_ratio_to_previous`
- `source_timeframe`

They also state that pre-2020 volume is not confirmed and 2025 HistData volume is all-zero/unusable. These are historical audit assertions, not a currently reproducible source bundle in this branch.

### Current consumer behavior
- `compatibility/market_state_contract_adapter_v1.py` treats a non-null `volume` input as available and sets `volume_state` to UNKNOWN if that input is absent.
- The canonical runner's required Market State fields do not include `volume`; it does not join the M1/TitanFX-derived volume source.
- `brain_row()` still sets `volume_available=False` and fills per-timeframe volume-regime placeholders with 0.0. The Brain is told volume is unavailable, so those placeholders must not be interpreted as observed volume.
- No `mtf_test2/M5.csv` through `D1.csv` files or versioned `VOLUME_CONFIRMATION_V2` producer implementation/contract were found among the inspected branch artifacts. The earlier audit docs do not supply their bytes or hashes.

### Compatibility audit

| Boundary | Existing source | Consumer | Result | Evidence / action |
|---|---|---|---|---|
| Historical source existence | 2020–2024 audit records | Reproducible GitHub runner input | MISSING_SOURCE | Restore the actual source files or governed immutable CI input plus hashes |
| Volume producer schema | Historical field names listed above | Market State / Brain volume fields | MISSING_SOURCE | Recover exact producer contract, types, units, timeframe semantics, and missing-vs-zero behavior |
| Timestamp mapping | `bar_close_timestamp` reported by lineage audit | Market State `timestamp` / event time | MISSING_SOURCE | Confirm completed-bar and availability semantics before any join |
| Volume availability | Non-null source volume | `volume_available` and volume regimes | ADAPTER_REQUIRED | After provenance approval, add a narrow join; set available only for valid, aligned source observations |
| Pre-2020 and 2025 | No verified pre-2020 source; 2025 HistData all-zero | Development/OOS pipeline | CONFLICT | Keep unavailable; never substitute 2020–2024 into 2025 or tune on 2025 |

### Exact artifacts required before connection
1. Original `VOLUME_CONFIRMATION_V2` producer code and its authoritative input/output contract.
2. The exact GBPUSD 2020–2024 M1/TitanFX source or derived six-timeframe CSV bundle, with SHA-256 and lineage.
3. Representative Market State Reader input/output contract and source rows showing how `volume` and `volume_state` are meant to relate.
4. Documentation/tests for `bar_close_timestamp`, M1 aggregation counts, timeframe boundaries, completed bars, missing vs true zero, and point-in-time joins.
5. Synthetic and reviewed-source tests for missing source, explicit zero, positive volume, stale data, and future/incomplete bars.

Do not build a replacement Volume engine. Do not change the current `volume_available=False` behavior until the source and contract are recovered and reviewed.

## 3. Freshness boundary
The Dynamic MTF adapter rejects future `available_at` values and uses exact event matching, but the source's completed-bar meaning and maximum validity are not established. Other canonical `merge_asof` sources still need source-specific freshness rules from their authoritative contracts. Do not invent a generic tolerance.

## 4. Protected governance
- 2025 remains locked OOS and was not read or used.
- Murphy remains technical context/direction; Nison remains confirmation/contradiction only.
- TIZ remains metadata/process-only; Similarity remains historical evidence only.
- Canonical Risk and the 3.0 minimum RR contract were not changed.
- No live execution, PR merge, or official backtest was performed.

## 5. Verification and status
At head `f18a84fe1ebb180058a4e528a13755dd89a74b62`, all five associated GitHub Actions workflows were reported completed successfully: Actions Smoke/OOS Guards, Workflow OOS/CLI Gates, Risk Contract Separation, Current Stack V5.4, and TIZ Metadata-Only Compatibility. The PR description reports 60 tests passed in each of the two compatibility-gate workflows. These are CI/contract checks, not proof of a full event-pipeline run with reviewed market-source bundles or an official backtest.

## 6. Next safe step
Restore the authoritative Dynamic MTF binding/producer artifacts and the original 2020–2024 Volume Confirmation source bundle/contracts into GitHub. Then perform a second compatibility audit against those exact artifacts before any runtime authorization or volume join.
