# Remote Exness MT5 Trading Platform — Master Brief V1

**Document status:** Initial governing brief / design baseline  
**Created:** 2026-12-04  
**Owner intent:** User-approved direction and project requirements  
**Implementation status:** NOT IMPLEMENTED by this document  
**Execution status:** NOT_RUN  
**Default environment:** Exness + MetaTrader 5 (MT5)  
**Access requirement:** Responsive web dashboard usable from desktop and mobile, remotely from anywhere

> This document is the durable reference for future work. Update it through reviewed commits as decisions, contracts, code, and test evidence become available. A statement in this document is a requirement or plan unless explicitly marked VERIFIED with an artifact.

---

## 1. User's objective

Build a complete, reliable, maintainable automated trading platform connected to the user's Exness account through MetaTrader 5. The user wants:

- A working trading program, not only an indicator or static analysis page.
- A remote dashboard accessible from a computer and mobile phone from anywhere.
- Live account/market monitoring, analysis, decision explanations, risk visibility, trade monitoring, history, and alerts.
- The ability to progress through implementation and testing without abandoning the project at the first error.
- GitHub to retain the requirements, architecture, decisions, blockers, test evidence, and next actions so future sessions can resume accurately.
- The option to build a separate supporting system if required, while preserving and reusing compatible parts of the existing AI Trading Assistant / Decision Brain rather than rebuilding valuable work blindly.

The system must not promise profits, perfect reliability, or zero bugs. It must make failures visible, fail safely, and provide reproducible evidence.

## 2. Project identity and source-of-truth policy

Primary repository: `refaey11/AI-Trading-Assistant-Workspace`

Known development branch: `current-stack-dev-backtest-2016-2024-v3`  
Known base commit at this brief's creation: `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`

This brief is initially recorded on a dedicated documentation branch. It is not a merge into the development branch or `main`.

Source-of-truth order:
1. Latest authoritative project handoff / Master Knowledge Base and protected project artifacts.
2. Current canonical source code, contracts, tests, and verified runtime artifacts.
3. This master brief for the remote MT5 platform requirements and approved architecture direction.
4. GitHub PR descriptions and historical notes as provenance evidence, not proof of runtime readiness.

Every future session must:
- Read this brief and the latest handoff before acting.
- Verify current branch, HEAD, relevant PRs, files, and workflow evidence.
- Record what changed and what was actually tested.
- Never assume a previous session completed work without checking artifacts.
- Keep unresolved items visible; never silently convert unknown into PASS.

## 3. Non-negotiable existing AI Trading Assistant governance

The existing Decision Brain is a valuable component and must not be discarded or rebuilt from scratch without an explicit, evidence-based reason.

- Murphy: primary technical context, structure, and directional evidence.
- Nison: confirmation or contradiction only; cannot independently generate direction.
- Trading in the Zone (TIZ): process/psychology metadata or gate only according to the latest authoritative contract; never a direction generator.
- Similarity / Historical Memory: historical evidence only; never the sole decision maker and never an override of hard gates.
- Risk Engine: hard gate. Current canonical minimum RR is 3.0 with tolerance 1e-12, subject to confirmation against the latest authoritative contract before integration.
- Decision Brain: existing synthesis layer; inspect and reuse its real implementation and contracts.
- Rule adapters: boundary normalization only; do not duplicate registries or change rule semantics.

Historical development governance:
- Use 2016–2024 only for governed development and validation unless a newer approved governance decision says otherwise.
- 2025 is locked OOS. Do not read it, download it, train on it, tune on it, calibrate on it, or use it for implementation/threshold selection.
- Never weaken the canonical 3R risk gate or mix it with legacy/research/OOS adapter parameters.
- No automatic merge. Never push experimental work to `main`.
- No live orders until all required gates pass and the user separately approves live trading.
- No CircleCI usage.

## 4. Existing components discovered at initial audit

These are initial compatibility observations, not approvals to merge or deploy.

| Existing artifact | Observed purpose/state | Initial classification for platform |
|---|---|---|
| PR #120 — Live Decision Runtime V1 | Draft; composes existing Brain V1 / Three-Book evaluator; emits SIGNAL_ONLY; no broker orders. Its description identifies unresolved six-timeframe MTF producer semantics and missing live MT5 snapshots / broker lot sizing / Demo execution adapter. | REUSE CANDIDATE after full code/contract audit; execution remains BLOCKED |
| PR #146 — MT5 Read-only Monitor Bootstrap | Draft; Python MT5 read-only monitor prototype; not verified against user's local terminal; no tests/run against local MT5 claimed. | REUSE CANDIDATE for read-only connectivity after code review and actual Demo verification |
| PR #147 — MT5 Raw Capture V1.3 clock audit | Draft; documents raw capture timestamp/availability uncertainties and pending six-timeframe, clock, and symbol-filtering evidence. | ADAPTER_REQUIRED / BLOCKED pending clock and capture evidence |
| PR #148 — MTF M1 Source Intake Gate V1 | Draft; fail-closed structural archive intake for isolated 2016–2024 annual files; archive bytes/authenticity and timestamp semantics remain unverified. | REUSE CANDIDATE for intake QA only; not production market data authentication |

The above PRs are open drafts and are not treated as integrated or production-ready. Inspect their exact changed files and tests before reusing anything. Do not merge them merely because their workflows or synthetic tests pass.

Known unresolved Decision Runtime blocker:
- The exact six-timeframe numeric MTF producer/formula, timestamp lineage, and missing-value semantics are not yet established.
- Do not invent `mtf_trend_score`, trend-regime formulas, UTC conversions, or imputation behavior.
- A strict missing-evidence result must remain NOT_EVALUABLE / ABSTAIN / NO_TRADE as specified by the current contract.

## 5. Target architecture

### 5.1 MT5 execution host

A Windows VPS is the preferred execution host because the MetaTrader 5 desktop terminal and its Python integration / Expert Advisor need a stable Windows environment.

Responsibilities:
- Run the official MT5 terminal logged into the user's Exness account.
- Run a local Python agent/service that communicates with MT5.
- Read account, symbol specifications, ticks, closed bars, positions, orders, and deal history through supported MT5 interfaces.
- Pass normalized, provenance-bearing snapshots to the decision service.
- Receive only authorized, idempotent execution intents.
- Record broker responses and reconcile local state against MT5 after restarts and disconnects.

The agent must not expose the MT5 terminal or its control interface directly to the public internet.

### 5.2 Remote control plane and dashboard

Preferred initial design:
- Responsive web dashboard / PWA for desktop and mobile.
- Secure backend API (FastAPI is a candidate, not a final commitment).
- WebSocket or equivalent authenticated channel for live updates.
- Durable database (PostgreSQL is a candidate, subject to deployment and operations review).
- Secure outbound connection from the VPS agent to the backend.
- TLS in transit, strong authentication, 2FA where supported, role/permission separation, secret management, audit logs, rate limiting, and session revocation.

The dashboard must never store or display the Exness account password. Do not expose MT5 ports publicly. Do not place broker credentials in source code, GitHub, logs, screenshots, or dashboard configuration.

### 5.3 Logical flow

`Exness account <-> MT5 terminal on Windows VPS <-> local MT5 agent <-> authenticated secure channel <-> backend API / database <-> responsive dashboard + alerts`

The Decision Brain / governed analysis service connects to the evidence and decision flow. The execution service is a separate, permissioned boundary and may only accept a risk-authorized, validated order intent.

## 6. Dashboard scope

The dashboard should provide:

1. Account overview: balance, equity, free margin, margin level, currency, server, and account mode (Demo/Real).
2. Market view: approved symbols, bid/ask, spread, last update, closed candles, data freshness, and feed/connection status.
3. Decision view: market context, Murphy evidence, Nison confirmation/contradiction, MTF status, memory evidence, TIZ metadata, Brain result, and explicit abstention reasons.
4. Risk view: canonical risk contract version, RR, stop/target evidence, exposure, daily loss/drawdown limits, margin constraints, and blocked reasons.
5. Open positions: ticket, symbol, side, volume, entry, SL/TP, floating P/L, age, and reconciliation state.
6. Orders/deals/history: broker-confirmed lifecycle, not merely locally requested actions.
7. Monitoring: MT5 connection, backend health, data freshness, clock status, queue status, worker health, and last successful reconciliation.
8. Alerts: connection loss, stale data, rejected order, risk block, daily threshold, unexpected position, service restart, and emergency-stop state.
9. Settings: allowed symbols, Demo/Live environment label, risk policy selection from approved versions, alert preferences, and user/session security.
10. Audit trail: who initiated an action, when, which contract/version authorized it, input evidence IDs, broker response, and final reconciled state.

## 7. Execution safety and operational controls

Mandatory safe defaults:
- Start read-only and Demo-only.
- Live trading is disabled by default.
- No order may be sent without a complete validated intent and explicit risk authorization.
- No credentials or secrets committed to GitHub.
- No silent retry of a potentially non-idempotent order.
- Every order request has a unique idempotency key / client correlation ID.
- After timeout or reconnect, reconcile broker state before retrying.
- Verify broker symbol properties, volume min/max/step, tick size/value, contract size, stops/freeze levels, filling mode, trading sessions, and account currency.
- Use MT5 broker-side calculation such as `OrderCalcProfit` and verified symbol/account properties for lot sizing; never treat generic Risk Engine position_size as broker lots without a validated adapter.
- Separate emergency stop (block new entries) from close-all (separate, explicit, high-friction confirmation).
- On stale data, clock uncertainty, disconnect, missing evidence, risk failure, or reconciliation mismatch: fail closed and block new entries.
- Protect against duplicate orders, partial fills, requotes, rejected orders, invalid stops, market closed, insufficient margin, and terminal/backend restarts.

No guarantee of profit or absence of defects. Reliability must be demonstrated through fault-injection, restart, reconnect, duplicate-message, and reconciliation tests.

## 8. Core contracts to design and version

Do not implement these as loosely coupled ad-hoc dictionaries. Define versioned schemas and compatibility tests for:

- `AccountSnapshot`: account identity alias, server, environment, balance/equity/margin, currency, as-of time, source, freshness.
- `MarketSnapshot`: symbol, timeframe, bid/ask, spread, tick time, bar open/close times, OHLCV definition, source, availability time, clock status.
- `DecisionEvidence`: immutable evidence IDs, source/version, as-of and available-at timestamps, timeframe, provenance, status.
- `DecisionResult`: Brain status, directional context vs candidate vs NO_TRADE, explanation, evidence references, abstention reasons, risk status.
- `RiskAuthorization`: contract/version, account snapshot ID, proposed risk, RR, exposure, broker constraints, decision, expiry, and reason.
- `OrderIntent`: unique idempotency key, symbol, side, volume, order type, price policy, SL/TP, expiry, risk authorization ID, environment, and correlation ID.
- `BrokerOrderReceipt`: request/result codes, broker order/deal/ticket IDs, filled volume/price, partial-fill status, timestamps, and raw response reference.
- `PositionSnapshot` / `ReconciliationResult`: broker-observed state vs expected state and mismatch handling.
- `AuditEvent`: actor, action, timestamps, software/contracts versions, evidence IDs, request/response references, and outcome.
- `AlertEvent`: severity, category, deduplication key, delivery state, and acknowledgement.

All timestamps must state timezone and semantics. Distinguish event time, source time, available-at time, ingestion time, and decision time. UTC normalization is permitted only when the source clock/timezone contract is proven.

## 9. Compatibility audit matrix — initial

| Area | Existing source | Target consumer | Result | Safe action |
|---|---|---|---|---|
| Decision Brain | Existing Brain V1 / V1.1 and PR #120 runtime candidate | Decision service | ADAPTER_REQUIRED / partially evidenced | Inspect exact schemas and MTF producer dependency; no rebuild |
| Murphy | Existing canonical rules and allowlist | Evidence/decision service | REUSE CANDIDATE | Bind exact IDs/statuses and provenance |
| Nison | Existing 44-rule confirmation layer | Evidence/decision service | REUSE CANDIDATE | Preserve confirmation-only authority |
| TIZ | Existing process/psychology artifacts | Decision metadata | ADAPTER_REQUIRED | Confirm latest metadata-only vs gate contract |
| Similarity | Existing historical memory | Decision explanation | COMPATIBLE only as evidence | Never generate direction or override gates |
| Risk | Canonical Risk Engine | Risk authorization service | ADAPTER_REQUIRED | Version exact contract; preserve minimum 3R and fail-closed behavior |
| MTF numeric producer | Formula/timezone/missing semantics not recovered | Decision service | MISSING_SOURCE / BLOCKED | Recover producer contract or approve separately versioned replacement |
| MT5 read-only link | PR #146 prototype | Local agent | ADAPTER_REQUIRED | Code review, install and verify against user's Demo terminal |
| MT5 raw capture | PR #147 audit | Market data pipeline | MISSING_SOURCE / BLOCKED for trusted clock | Prove clock, six-TF boundary, symbol allowlist, restart behavior |
| Broker lot sizing | Not yet verified | Execution adapter | MISSING_SOURCE | Implement and test with MT5 symbol/account properties |
| Remote dashboard | No verified existing implementation identified in this initial pass | User-facing control plane | MISSING_SOURCE | Search repo fully before creating UI/backend |
| Auth / database / alerting | No verified existing implementation identified in this initial pass | Remote control plane | MISSING_SOURCE | Search repo and deployment assets before choosing stack |

## 10. Phased delivery plan and acceptance gates

### Phase 0 — Repository and deployment compatibility audit
- Inspect full repo tree for existing frontend, backend, auth, database, monitoring, deployment, MT5, and execution components.
- Inspect PR #120/#146/#147/#148 exact code and tests.
- Produce an evidence-backed reuse/adapt/block matrix.
- Confirm VPS requirements and secure topology.
- Do not create duplicate services before the search is complete.

**Exit gate:** signed-off architecture and contracts, no unresolved collision with existing components.

### Phase 1 — Read-only MT5 Demo connectivity
- Install/configure MT5 terminal on Windows host.
- Connect Python agent.
- Read account metadata, ticks, symbol specs, closed bars, positions, and history.
- Validate source timestamps and freshness.
- Add heartbeat, reconnect, and health status.
- No trading functions invoked.

**Exit gate:** reproducible Demo connection test, correct read-only snapshots, restart/reconnect tests, no order API usage.

### Phase 2 — Secure remote dashboard
- Authentication and 2FA where supported.
- Account/market/position monitoring.
- Health, data freshness, audit log, and alerts.
- Remote access from desktop and mobile.
- Verify authorization boundaries and security controls.

**Exit gate:** security review and remote end-to-end read-only acceptance.

### Phase 3 — Decision Brain integration (signal-only)
- Recover and reuse existing Brain/runtime contracts.
- Resolve MTF producer blocker.
- Connect real MT5 snapshots through tested adapters.
- Preserve Murphy/Nison/TIZ/Similarity/Risk roles.
- Display decision evidence and NO_TRADE reasons.
- Do not submit broker orders.

**Exit gate:** single real-event E2E evidence with source-to-decision lineage and no synthetic broker/risk inputs.

### Phase 4 — Demo execution adapter
- Implement broker-specific lot sizing and order validation.
- Add idempotent order intent/receipt lifecycle.
- Demo-only execution permission.
- Test open/modify/close, partial fills, rejections, timeout, reconnect, restart, and reconciliation.
- Separate stop-new-entries and close-all controls.

**Exit gate:** independently reviewed Demo execution and safety test evidence. No live enablement.

### Phase 5 — Governed evaluation and reliability
- Use only the approved official runner and verified data lineage.
- Follow current project data governance (2016–2024 development; 2025 locked OOS).
- Evaluate costs, spread, slippage, lookahead, leakage, event funnel, and risk.
- Fault-inject connection and service failures.
- Maintain reproducible release manifests.

**Exit gate:** authoritative evaluation artifacts and all operational safety gates passed. A successful CI workflow alone is not sufficient.

### Phase 6 — Live readiness review
- Separate explicit user approval required.
- Security, risk, broker, operational, and rollback reviews.
- Live mode remains disabled until approval and documented acceptance.
- Start with conservative user-approved limits and manual supervision.

**Exit gate:** explicit live approval recorded separately from this design brief.

## 11. Testing strategy

Each phase must have:
- Unit tests for schema validation, calculations, state transitions, and fail-closed behavior.
- Contract tests between producer and consumer versions.
- Integration tests against Demo MT5 where relevant.
- End-to-end tests with captured provenance and reproducible IDs.
- Negative tests for missing/stale/conflicting evidence.
- Fault-injection for disconnects, timeouts, duplicates, partial fills, rejected requests, restart, and clock drift.
- Security tests for authentication, authorization, secret leakage, session revocation, and remote access.
- Regression tests protecting existing Brain, book rules, risk contracts, and historical governance.
- Test report stating PASS / FAIL / NOT_RUN, environment, exact commit, test command, and artifacts.

Never label a phase complete based on a plan, code review alone, synthetic tests alone, or an unverified user-reported runtime.

## 12. Work discipline: do not stop at the first error

The user expects persistent engineering follow-through. For each blocker:
1. Capture the exact error, environment, commit, and reproduction steps.
2. Classify it: source/data, dependency/install, environment, schema/contract, logic, broker, network/security, or test harness.
3. Identify the smallest safe diagnostic that does not violate governance.
4. Reproduce the issue where possible.
5. Fix only within the authorized boundary and on an isolated branch.
6. Add a regression test.
7. Run focused tests, then relevant regression tests.
8. Record evidence and remaining risks.
9. If blocked by missing external access, provide exact user action needed and continue all independent work.
10. Never hide a failure, invent a pass, bypass a safety gate, or claim completion prematurely.

If a tool or environment is unavailable, switch to another supported diagnostic route where possible; report the limitation precisely and preserve a clear next action.

## 13. Change and GitHub workflow

- Every implementation unit gets a dedicated branch and PR.
- Keep PRs small and single-purpose.
- Include compatibility audit, files changed, exact tests, runtime evidence, security implications, rollback, and unresolved blockers.
- Preserve raw capture files and frozen source artifacts.
- No edits to `main`; no automatic merges.
- Do not merge any PR without explicit user approval.
- Update this master brief or a linked status log after material architecture or gate decisions.
- Link every relevant PR, workflow run, commit, and test artifact.
- Do not use CircleCI.

## 14. Current verified starting point (2026-12-04)

- Development branch `current-stack-dev-backtest-2016-2024-v3` was read and its HEAD verified as `34f2f8ca89d0cb1b437d0bdf8bd9fbfd7e5a2f6e`.
- `README.md`, `PROJECT_INDEX/MASTER_PROJECT_STATE_2026-08-19.md`, and `PROJECT_INDEX/DO_NOT_TOUCH.md` were inspected on that branch.
- PR #120, #146, #147, and #148 metadata/descriptions were inspected.
- A dedicated documentation branch was created for this brief.
- This document is a requirements/architecture reference only. No dashboard, API, database, VPS, MT5 connection, or execution adapter was built or tested in this action.
- No trade was placed.
- No 2025 data was used.

## 15. Immediate next actions

1. Complete a full repository inventory for existing UI/API/auth/database/monitoring/deployment/MT5/execution code and workflows.
2. Inspect the exact code and tests in PR #120, #146, #147, and #148.
3. Publish a dated compatibility audit and final component reuse map.
4. Define versioned API/event schemas and threat model.
5. Start Phase 1 read-only MT5 Demo verification before any order-capable code.

---

**Operating principle:** Keep building, testing, diagnosing, and documenting. Do not confuse persistence with bypassing controls: when a blocker appears, investigate it and find a safe next step; never weaken governance or invent evidence to make progress look faster.


## 16. First compatibility audit update — 2026-12-04

Detailed report: [REMOTE_MT5_PLATFORM_COMPATIBILITY_AUDIT_2026-12-04.md](REMOTE_MT5_PLATFORM_COMPATIBILITY_AUDIT_2026-12-04.md).

Verified on the audited development base:
- Recursive Git tree: 922 entries / 839 files; not truncated.
- Existing Decision Brain V1, Murphy/Nison evaluators, memory boundaries, market evidence adapter, MTF binding/join code, Gate 3C single-event runner, and canonical Risk Engine integration are present.
- No verified remote dashboard, frontend, API service, auth service, database deployment, alert service, or broker order executor was found on that base.
- No root dependency/deployment manifests (`pyproject.toml`, `requirements.txt`, `package.json`, `Dockerfile`, `docker-compose.yml`) were present.
- PR #120 is a draft based on a different branch; it is a SIGNAL_ONLY candidate and is not integrated into the audited development base.
- PR #146 contains a read-only MT5 bootstrap prototype, not verified on the user's Windows terminal.
- PR #147 is an audit document and retains unresolved clock/six-timeframe acceptance blockers.
- PR #148 is structural annual archive intake only; it does not authenticate source or clock semantics.
- Existing `mtf_brain_input_join_v1.py` uses `pd.to_datetime(..., utc=True)`; this can localize naive timestamps to UTC without proving source timezone. Do not treat that as clock authentication.
- Legacy `risk_execution_runtime_v1.py` is not the canonical 3R gate and must not be used for broker sizing/execution.
- `rule_adapter_execution_bridge_v1.py` maps decision events; it is not a broker order executor.

**Phase 0:** PARTIALLY COMPLETE — inventory and initial compatibility classifications are recorded. Formal schemas, threat model, exact PR stack reconciliation, and deployment review remain open.

**Audit execution:** source inspection only. No tests were executed in this audit. No product code changed. No MT5 connection or trade was attempted. No 2025 data was read or used.


## 17. First implementation increment — 2026-12-04

PR [#150 — Remote Platform Contracts V1](https://github.com/refaey11/AI-Trading-Assistant-Workspace/pull/150) was opened from isolated branch `feature/remote-platform-contracts-v1-2026-12-04`, based directly on the approved development base SHA.

Added under `remote_platform/`:
- Strict Pydantic contracts for account snapshots, market snapshots, decision results, risk authorizations, audit events, and alerts.
- Explicit UTC-only validation. Unverified source-clock records cannot populate normalized UTC bar-open/bar-close/availability fields.
- Decision state invariants: non-signal results must be NO_TRADE with explicit reasons.
- Risk authorization V1 requires minimum 3R, a risk contract version, an account snapshot reference, and expiry; the schema validates output and does not calculate risk.
- Audit metadata rejects sensitive credential/account-number keys.
- Scoped package metadata and a dedicated GitHub Actions unit-test workflow.

**Verification:** GitHub Actions run [47225896866](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47225896866), job `contract-tests`, completed **SUCCESS**. This is a schema/unit-test pass only, not MT5, broker, dashboard, deployment, or trading verification.

**Implementation status:** contracts V1 added on an unmerged draft PR. No MT5 connection, dashboard, API server, database, order endpoint, or broker execution exists yet. No 2025 data used.


## 18. Minimal read-only health API increment — 2026-12-04

PR [#151 — Minimal Read-only Remote Platform Health API V1](https://github.com/refaey11/AI-Trading-Assistant-Workspace/pull/151) is a draft stacked on PR #150.

Added:
- Optional FastAPI service dependency.
- `GET /healthz` and `GET /api/v1/health` only.
- Explicit `execution_enabled=false`.
- Interactive docs/OpenAPI disabled.
- Tests for the response and disabled docs routes.

**Verification:** GitHub Actions run [47226070447](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47226070447), job `api-tests`, completed **SUCCESS**.

This API is not ready for public deployment: authentication, TLS/reverse-proxy configuration, rate limiting, secrets management, and security review are not implemented. No account data or trading endpoints are exposed. No MT5 connection or orders are implemented.


## 19. Governed learning & improvement foundation — 2026-12-04

PR [#152 — Governed Learning and Improvement V1](https://github.com/refaey11/AI-Trading-Assistant-Workspace/pull/152) adds:
- Point-in-time learning observation contracts that bind decision IDs, evidence as-of time, source manifest hash, feature/Brain/Risk versions, and outcome windows.
- Outcome labels cannot become available before the outcome window closes; future features are rejected.
- NO_TRADE observations are retained without fabricated trade outcomes.
- Immutable dataset manifest and chronological train/validation split requirements.
- Candidate experiment records preserve champion/challenger versions, official run/validation artifact hashes, and measured metrics.
- Candidate evaluation remains blocked until the existing official 2016–2024 governed validation manifest reports PASS.
- Promotion is manual-only with approver and approval reference; automatic training and promotion are forbidden.
- 2026 forward/Demo observations may be recorded as OBSERVATION_ONLY but cannot enter candidate training under V1.

**Strict OOS correction:** 2025 is rejected from all learning observations and all dataset ranges, including observation-only. It is not used or read by this work.

**Verification:** GitHub Actions:
- [47226734136](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47226734136) — `contract-tests`: SUCCESS.
- [47226734502](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47226734502) — `api-tests`: SUCCESS.

These are contract/API unit tests only. No ML training, tuning, backtest, live data intake, MT5 connection, or broker execution was run. PR #152 remains a draft stacked on #151 and #150.


## 20. Durable learning observation store — 2026-12-04

PR [#153 — Append-only Learning Observation Store V1](https://github.com/refaey11/AI-Trading-Assistant-Workspace/pull/153) adds:
- SQLite-backed durable observation storage.
- Append-only SQL triggers prevent UPDATE and DELETE.
- Idempotent append keyed by `decision_id`; exact retries are safe, conflicting duplicate payloads are rejected.
- Canonical JSON payload SHA-256 stored with each observation.
- Retrieval by decision ID and record counts by dataset-use class.

**Verification:**
- [47226977477](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47226977477) — `contract-tests`: SUCCESS.
- [47226977382](https://github.com/refaey11/AI-Trading-Assistant-Workspace/actions/runs/47226977382) — `api-tests`: SUCCESS.

These are unit tests for contracts/API/store only. This store is not deployed or connected to MT5 yet; no model training, backtest, or broker execution was performed.

**Dependency chain:** #150 contracts → #151 read-only health API → #152 learning governance → #153 append-only observation store. All remain draft/unmerged.
