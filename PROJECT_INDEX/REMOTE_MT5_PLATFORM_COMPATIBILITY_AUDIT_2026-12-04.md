# Remote Exness MT5 Platform — Compatibility Audit 01

**Date:** 2026-12-04  
**Audit mode:** PROJECT_AUDIT / read-only repository review  
**Repository:** `refaey11/AI-Trading-Assistant-Workspace`  
**Audited base:** `current-stack-dev-backtest-2016-2024-v3`  
**Base SHA:** `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`  
**Audit branch:** `docs/remote-mt5-platform-master-brief-2026-12-04`  
**Code changes to product:** NONE  
**Tests executed in this audit:** NONE (GitHub source inspection only)  
**2025 data:** NOT READ / NOT USED

## 1. Executive result

The repository contains substantial reusable Decision Brain, book-rule, evidence-normalization, MTF join, and risk-gate code. It does **not** contain a verified remote dashboard, web API service, authentication service, database deployment, alert delivery service, or broker order executor on the audited development base.

The correct strategy is therefore **reuse the existing decision/evidence/risk core and build a separate remote application/control plane around it**, with narrow versioned adapters. Do not rebuild the Decision Brain, book knowledge, or rule evaluators.

The first operational milestone remains read-only MT5 Demo connectivity. No order-capable code should be connected until MTF/time provenance, broker sizing, risk authorization, and Demo execution safety are proven.

## 2. Inventory method and scope

- Read the recursive Git tree for the exact audited base SHA. GitHub returned 922 tree entries / 839 files; the tree was not truncated.
- Inspected repository entry/readme, project handoff, protected controls, selected runtime/adapter/risk files, and PR patches/metadata for #120, #146, #147, #148.
- Searched code for dashboard, frontend, API server, FastAPI, MT5, execution, database, authentication, WebSocket, monitoring, alerts, and deployment terms.
- Checked root-level conventional dependency/deployment manifests (`pyproject.toml`, `requirements.txt`, `package.json`, `Dockerfile`, `docker-compose.yml`); none were present at repository root on the audited base.
- This was a source inventory and compatibility review, not a local checkout, build, runtime test, VPS test, or MT5 connection test.

## 3. Existing reusable assets

| Component | Source artifact(s) | Finding | Classification |
|---|---|---|---|
| Decision Brain V1 | `RECOVERED_SOURCES/DECISION_BRAIN_V1/decision_brain.py`, `DECISION_BRAIN_V1_SPEC.json` | Existing recovered Brain source and spec are present. Preserve and call through an audited boundary. | REUSE |
| Brain orchestration | `RUNTIME/DECISION_RUNTIME_V1/full_brain_runtime_bridge_v1.py`, `gate3c_single_event_e2e_v1.py` | Existing bridge and single-event E2E runner exist. Runner requires a pre-extracted event and explicit MTF fields; it does not collect live MT5 data. | REUSE WITH AUDIT |
| Murphy | `MURPHY_EVALUATORS_V1/`, `RUNTIME/MURPHY_EVALUATORS_V1/`, `runtime/murphy/`, `governance/DECISION_BRAIN_RULE_ALLOWLIST_V1.json` | Many rule evaluators, tests, allowlists, and evidence adapters exist. Preserve frozen semantics and authoritative allowlists. | REUSE |
| Nison | `RUNTIME/NISON_EVALUATORS_V1/`, `NISON/`, `bridges/nison_evaluator_to_evidence_bridge.py` | Runtime coverage for the 44-rule confirmation layer and bridge/tests exists. | REUSE |
| TIZ | `03_TIZ/`, `RUNTIME/TIZ_PROCESS_GATE_V1/tiz_process_gate_v1.py`, `docs/TIZ_DECISION_AUTHORITY_CHANGE_2026-11-12.md` | Process/psychology component exists; exact optional-vs-required gate semantics must follow latest canonical TIZ decision. Never direction-generating. | ADAPTER_REQUIRED |
| Similarity / memory | `compatibility/similarity_memory_v2_boundary.py`, `compatibility/memory_evidence_package_v1.py`, `compatibility/historical_context_memory_boundary_v1.py`, `compatibility/historical_outcome_memory_boundary_v1.py` | Existing memory boundaries and tests exist. Must remain evidence-only. | REUSE |
| Market evidence pipeline | `market_pipeline/run_073/market_pipeline_evidence_adapter.py`, `MARKET_PIPELINE_EVIDENCE_NORMALIZATION_CONTRACT_V1.json` | Evidence normalization only; no direction, SL/TP, or sizing. Existing contract says H4/H1 roles and M15 unavailable in that adapter. | REUSE FOR ITS STATED SCOPE |
| MTF binding / resolver | `compatibility/dynamic_mtf_binding_adapter_v1.py`, `compatibility/dynamic_mtf_runtime_resolver_v1.py`, `RUNTIME/DECISION_RUNTIME_V1/mtf_brain_input_join_v1.py`, `BACKTEST/mtf_source_contract_gate_v1.py` | Join/adapter/gate code exists; it is not proof of the missing numerical six-timeframe feature producer. | ADAPTER_REQUIRED / PRODUCER BLOCKED |
| Canonical risk integration | `RUNTIME/RISK_ENGINE_INTEGRATION_V1/risk_engine_integration_v1.py` and its tests | Enforces 0.5–4 ATR stop range, minimum RR 3.0 (tolerance 1e-12), risk budget cap, and drawdown breaker. This is the candidate canonical gate. | REUSE AFTER CONTRACT PIN |
| Legacy risk runtime | `risk_engine/risk_execution_runtime_v1.py` and tests | Research-style profile/size calculator; it does not enforce the canonical 3R target rule and its `position_size` is not broker lots. | BLOCKED FOR LIVE EXECUTION |
| Rule execution bridge | `ADAPTERS/rule_adapter_execution_bridge_v1.py` | Converts an existing decision object into an event and can set `execution_ready`; it does not communicate with a broker, validate MT5 symbol properties, provide idempotency, or reconcile positions. | REUSE ONLY AS LEGACY EVENT ADAPTER; NOT EXECUTOR |
| Gate 3C | `RUNTIME/DECISION_RUNTIME_V1/gate3c_single_event_e2e_v1.py` | Composes a single supplied event, rejects missing seven MTF inputs, validates Murphy/Nison and authoritative risk envelope, then calls Brain bridge. Does not acquire data or place orders. | REUSE AS GOVERNED E2E CANDIDATE |
| Dashboard / remote API / auth / DB / alerts | No matching implementation or deployment package found in audited tree | No verified remote control plane exists on this base. | NEW BUILD REQUIRED |
| MT5 local read-only agent | PR #146 files, not on audited base | Small Python polling prototype with Demo/trial metadata string guard; read-only only; not locally verified on user's PC in this audit. | REUSE CANDIDATE AFTER HARDENING |
| MT5 raw capture V1.3 | PR #147 documentation patch; source not introduced by that PR | Useful audit evidence; unresolved native EA clock, missed-bar, allowlist, and six-TF acceptance. | BLOCKED FOR CANONICAL JOIN |

## 4. Important compatibility findings

### 4.1 MTF timestamp admission is not safe to promote as UTC

The existing `RUNTIME/DECISION_RUNTIME_V1/mtf_brain_input_join_v1.py` calls:

`pd.to_datetime(df["timestamp"], utc=True, errors="coerce")`

Pandas can interpret naive timestamps as UTC when `utc=True` is supplied. That operation does not prove the source timestamps were UTC. Therefore the adapter's successful parse/as-of join must not be treated as clock authentication. A future strict adapter must reject naive timestamps unless the producer contract explicitly declares and proves the timezone/clock semantics. Do not edit the existing join in place before compatibility review.

### 4.2 Six-timeframe numeric producer remains unresolved

The seven Brain fields are:
- `mtf_trend_score`
- `M5_trend_regime`
- `M15_trend_regime`
- `M30_trend_regime`
- `H1_trend_regime`
- `H4_trend_regime`
- `D1_trend_regime`

The repository contains readers, binders, resolvers, joins, contracts, and source audits, but the exact authoritative producer/formula, timezone, and missing-value semantics are not proven by the audited base. Do not synthesize values, infer UP/DOWN encodings, or impute missing values. Keep the Brain MTF dependency BLOCKED / NOT_EVALUABLE until source closure or a separately approved, versioned replacement.

### 4.3 Canonical risk and old risk prototypes are not interchangeable

The candidate canonical runtime integration explicitly uses minimum RR 3.0, stop range 0.5–4 ATR, and drawdown breaker. The older `risk_engine/risk_execution_runtime_v1.py` computes a generic size from risk money divided by stop distance, uses research profiles, and does not enforce the canonical RR rule. It must not be wired into broker execution or substituted for the canonical Risk Engine.

Even the canonical Risk Engine's generic `position_size` must not be assumed to equal MT5 lots. A broker adapter must use live account/symbol properties and MT5 profit/margin calculations, then revalidate risk after lot-step rounding.

### 4.4 PR #120 is not on the audited development base

PR #120 is draft and based on `compatibility-remediation-time-risk-tiz-2026-11-16`, not on the audited development branch. Its new live runtime emits `SIGNAL_ONLY` and explicitly disables orders. Its synthetic tests do not resolve the real MTF producer. It is a candidate source to port/rebase only after stack/dependency review, not code already integrated into the current development base.

### 4.5 PR #146 is read-only and requires hardening

The PR #146 monitor:
- calls MT5 initialize/account_info/symbol_select/tick/copy_rates and shutdown;
- has no order-send/modify/close APIs;
- checks for `demo` or `trial` substrings in server/company metadata, which is only a heuristic, not broker account authentication;
- uses a manually selected symbol/timeframe and polls in a loop;
- does not provide a durable event envelope, reconnect state machine, service manager, remote secure channel, audit DB, or dashboard;
- interprets MT5 Python timestamps as UTC, which must be checked against the official integration contract and actual broker/terminal evidence before joining to any source with unverified clock semantics.

Its README explicitly says it has not been run on the user's Windows PC/terminal. Treat it as a bootstrap, not verified connectivity.

### 4.6 PR #147 raw capture status

PR #147 is documentation-only. It records that raw MQL5 bar timestamps are not yet promoted to trusted UTC, only three supplied same-bar comparisons were positive spot checks, and six-timeframe boundary/quiet-feed/restart evidence, Forex symbol allowlisting, and host clock uncertainty remain incomplete. Do not promote V1.3 to the canonical MTF join yet.

### 4.7 PR #148 is structural intake only

PR #148 adds isolated annual archive structural validation for 2016–2024. It explicitly does not authenticate provider identity, timezone, availability, native bar IDs, or MTF producer semantics. It is useful intake QA only, not a live feed or Brain input source. Do not open mixed-year archives or inspect 2025.

## 5. Compatibility matrix / target decisions

| Area | Decision | Required next work |
|---|---|---|
| Decision Brain V1 | REUSE | Pin source/spec version and build a stable call boundary; regression-test unchanged behavior |
| Murphy/Nison evaluators | REUSE | Confirm canonical registries and evidence envelope versions |
| TIZ | ADAPTER_REQUIRED | Read latest authoritative TIZ decision and lock optional/process-gate behavior |
| Similarity/history | REUSE AS EVIDENCE ONLY | Preserve direction isolation and point-in-time retrieval |
| Market pipeline | REUSE FOR EVIDENCE NORMALIZATION | Validate source freshness and data semantics |
| Six-TF MTF producer | BLOCKED | Recover exact producer or propose separately versioned replacement with evidence and approval |
| Existing MTF timestamp join | BLOCKED FOR TRUSTED UTC | Add strict clock/timezone admission adapter; no silent localization |
| Canonical Risk Engine | REUSE | Pin version and expose a risk authorization contract |
| Legacy risk sizing prototype | BLOCKED | Do not connect to execution |
| Existing rule execution bridge | LIMITED REUSE | It is an event mapper, not a broker executor |
| PR #120 runtime | CANDIDATE / NOT IN BASE | Reconcile branch ancestry and MTF/TIZ contracts before porting |
| PR #146 MT5 monitor | CANDIDATE / UNVERIFIED | Verify on user's Windows Demo terminal; harden reconnect, freshness, symbol specs, and account mode |
| PR #147 capture | BLOCKED FOR UTC JOIN | Complete six-TF comparisons, clock, symbol allowlist, missed-bar/restart evidence |
| PR #148 source intake | LIMITED REUSE | Keep as structural intake only; no source-authentication claims |
| Remote dashboard/backend/auth/DB/alerts | NEW BUILD | Design threat model and versioned API/events before implementation |
| Broker execution | NEW BUILD / BLOCKED | MT5-specific volume/risk adapter, idempotency, order receipts, reconciliation, Demo tests |

## 6. Recommended implementation topology

**MT5 host:** Windows VPS running the MT5 desktop terminal plus a local Python agent. Keep the terminal and local control interface private.

**Remote control plane:** separately deployed HTTPS API, authenticated WebSocket/event channel, database, alert worker, and responsive PWA dashboard. The VPS agent initiates an outbound authenticated connection. This avoids exposing MT5 ports to the internet.

**Decision plane:** existing Decision Brain and governed components remain the source of decision authority. The dashboard does not create direction. The execution service is a separate permissioned service that only accepts a validated order intent with an unexpired canonical risk authorization.

**Secrets:** broker credentials remain in MT5 terminal/user-controlled secure storage; no Exness password in GitHub, dashboard, logs, or chat.

## 7. Phase 0 result

<details>
<summary>Compatibility outcome</summary>

- Existing knowledge/decision/risk assets: substantial reuse possible.
- New dashboard/control plane: required.
- MT5 connection: read-only bootstrap exists in an unmerged PR, not yet verified on user's host.
- MTF source/clock contract: blocker.
- Broker-specific lot sizing and order lifecycle: missing.
- Live execution: blocked.
- Tests run in this audit: NONE.
- Product code modified: NONE.

</details>

Phase 0 is **PARTIALLY COMPLETE**: repository inventory and initial compatibility classification are complete for the audited base. Exact PR dependency review, formal API schemas, security threat model, and deployment choices remain open.

## 8. Next actions

1. Inspect the exact PR #120 branch ancestry/dependencies and decide whether to rebase/port its SIGNAL_ONLY runtime without merging.
2. Verify PR #146 on the user's Windows Demo MT5 terminal; do not ask for broker password in chat.
3. Define strict versioned `AccountSnapshot`, `MarketSnapshot`, `DecisionResult`, `RiskAuthorization`, `OrderIntent`, `BrokerOrderReceipt`, `PositionSnapshot`, `ReconciliationResult`, `AuditEvent`, and `AlertEvent` schemas.
4. Resolve MTF producer and clock admission independently of dashboard construction.
5. Build the remote dashboard/control plane as a new isolated component after schema and threat-model review.
6. Keep all order sending disabled until Demo execution adapter acceptance gates pass.

**Audit rule:** A passing synthetic unit test proves only the tested code path and fixture. It does not prove broker connectivity, authenticated source data, live market clock semantics, order safety, or profitability.
