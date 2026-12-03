# Remote Exness MT5 Platform — Sequential Execution Roadmap V1

**Status:** Governing execution plan / controlled baseline  
**Created:** 2026-12-04  
**Repository:** `refaey11/AI-Trading-Assistant-Workspace`  
**Parent reference:** `PROJECT_INDEX/REMOTE_MT5_TRADING_PLATFORM_MASTER_BRIEF_V1.md`  
**Execution policy:** One phase at a time. No phase may start until the prior phase's exit gate is evidenced and accepted.  
**Current product status:** NOT DEPLOYED; MT5 connection NOT VERIFIED; dashboard NOT BUILT; broker execution NOT ENABLED.

> This roadmap is the single operational checklist for delivering the remote Exness + MT5 platform. It is a plan, not proof of implementation. Update status only with commit-pinned code, test logs, and runtime evidence. Never mark a gate PASS from a plan, a PR description, or synthetic tests alone.

---

## 1. Mission and delivery rule

Deliver one usable, secure, remote trading platform around the existing AI Trading Assistant / Decision Brain. The user must eventually be able to open one private dashboard from desktop or mobile, monitor Exness/MT5, inspect evidence-backed decisions, review risk and trades, receive alerts, and inspect governed learning reports.

**No wandering rule:**
1. Work on exactly one active phase.
2. Before coding, state its scope, dependencies, compatibility audit, and acceptance tests.
3. Implement only what is required to pass that phase.
4. Run the exact tests and, where applicable, real environment verification.
5. Record evidence and update this roadmap.
6. Do not begin the next phase until the current phase is PASS.
7. If blocked, remain in the same phase and resolve the blocker. Do not quietly skip it or open unrelated work.
8. Any scope change requires a written reason and a roadmap update before implementation.

A phase may be marked **PASS** only when every mandatory acceptance item is evidenced. Otherwise use **IN_PROGRESS**, **BLOCKED**, or **NOT_STARTED**.

## 2. Fixed architecture

- **Broker / terminal:** Exness through MetaTrader 5.
- **Execution host:** Windows VPS running MT5 desktop terminal and a local Python agent.
- **Remote control plane:** HTTPS API, authenticated event channel, durable database, alert worker, and responsive web dashboard/PWA.
- **Agent connectivity:** Agent initiates outbound authenticated encrypted connection. Never expose MT5 terminal/control ports publicly.
- **Decision authority:** Existing Decision Brain and its governed components. Dashboard and learning service do not generate independent direction.
- **Learning:** Record point-in-time observations and mature outcomes; evaluate candidates offline under approved governance; promotion is manual only.
- **Execution:** Read-only first, then Demo only after all gates. Live trading disabled until a separate explicit approval.

Technology candidates (not irrevocable commitments): Python, FastAPI, PostgreSQL, WebSocket, and a PWA frontend. Confirm compatibility, operational cost, and security before locking deployment choices.

## 3. Protected project rules

These rules apply to every phase:

- Development/tuning scope remains 2016–2024.
- 2025 is locked OOS: do not read, download, inspect, filter, train, calibrate, tune, or use it for implementation selection.
- Murphy = technical context / direction.
- Nison = confirmation or contradiction only.
- Trading in the Zone = process/psychology only, never direction.
- Similarity / historical memory = evidence only, never sole decision authority.
- Existing Decision Brain and canonical knowledge are reused, not rebuilt.
- Canonical Risk Engine minimum RR remains 3.0 with tolerance 1e-12; do not weaken or blend with legacy/OOS adapters.
- Missing, stale, conflicting, or unverified evidence fails closed to abstention / NO_TRADE.
- Do not invent MTF formulas, timeframe encodings, timestamp timezone semantics, or missing values.
- Never treat generic Risk Engine position_size as MT5 lots. Broker sizing must use verified account/symbol properties and MT5 calculation.
- No secrets in GitHub, source, logs, screenshots, dashboard configuration, or chat. Never request the Exness password in chat.
- Emergency stop blocks new entries. Closing existing positions is a separate explicit, high-friction action.
- No live order without all gates and a separate explicit user approval.
- No profitability, production-readiness, or reliability guarantees.

## 4. Definition of done for the whole product

The product is complete only when all are true:

1. User can securely sign in from desktop and mobile.
2. Remote dashboard is deployed over HTTPS and accessible from anywhere.
3. Windows VPS MT5 Agent connects outbound securely and reports authenticated health.
4. Real Demo account/market/position snapshots arrive with verified timestamps, provenance, and freshness.
5. Existing Decision Brain processes a real event through the approved end-to-end path; MTF and clock blockers are resolved with evidence.
6. Dashboard explains decisions, NO_TRADE reasons, risk gates, open positions, history, and service health.
7. Alerts are delivered, deduplicated, and acknowledged.
8. Learning observations and outcomes persist; reports show sample sizes, time ranges, metrics, and version lineage.
9. Candidate improvements are evaluated only through the official governed runner and approved data scope; promotion remains manual.
10. Demo execution passes idempotency, order lifecycle, restart, reconnect, and reconciliation tests.
11. Emergency stop and close-position actions are separately tested and audited.
12. Release, rollback, backup, restore, and incident procedures are documented and exercised.

Live trading is a separate future decision, not part of the default definition of done.

## 5. Sequential phases and hard exit gates

### Phase 0 — Baseline recovery and dependency lock
**Status at roadmap creation: IN_PROGRESS / audit refresh required**

Scope:
- Recover the latest authoritative handoff, protected controls, and this master brief.
- Verify repository branches/HEADs and inspect exact diffs/files/tests for PRs #149–#153 and relevant candidate PRs #120/#146/#147/#148.
- Reconcile dependency chain and identify which PRs can be reviewed/accepted without conflicts.
- Verify the current contracts, learning policy/store behavior, API routes, and CI evidence from source, not PR text alone.
- Produce one compatibility matrix and a single ordered backlog.
- Confirm no existing app/service has been overlooked.

Exit gate (all required):
- Exact branch/commit and dependency map recorded.
- Every proposed reuse/integration is COMPATIBLE, ADAPTER_REQUIRED with a narrow adapter, or explicitly BLOCKED with owner/action.
- No unresolved contradiction in protected Decision Brain, TIZ, MTF, clock, or Risk semantics is hidden.
- Required unit/contract tests are rerun or their exact existing run/commit linkage is verified.
- User-facing status report states what is actually present vs absent.
- No product deployment or broker connection is claimed.

Do not start Phase 1 until Phase 0 is PASS.

### Phase 1 — Security design and authentication foundation
Scope:
- Threat model: dashboard, API, agent, database, secrets, browser sessions, alerts, and operator actions.
- Choose identity strategy (managed OIDC provider preferred unless compatibility/cost audit supports another option).
- Define MFA, session expiry/refresh rotation, revocation, recovery, rate limiting, CSRF/CORS, TLS, secure cookies, audit events, and least-privilege roles.
- Define separate identities/credentials for human user and VPS agent.
- Define production fail-closed configuration and test-only identity issuer for automated tests.
- No account, market, or trading endpoints exposed publicly before auth is enforced.

Exit gate:
- Threat model and abuse cases reviewed.
- Auth provider decision and deployment assumptions documented.
- Tests prove unauthenticated access denied, role boundaries enforced, expired/revoked sessions denied, CSRF/origin policy enforced where applicable, rate limits applied, and secrets absent from logs.
- Security review finds no critical/high unresolved issue.
- No broker credentials stored by the application.

### Phase 2 — Read-only MT5 Agent on Windows Demo
Scope:
- Audit and selectively reuse PR #146 after exact code review.
- Prepare Windows VPS prerequisites and MT5 terminal installation instructions.
- Verify Demo account mode using reliable broker/account properties, not string heuristics alone.
- Implement read-only account, symbol specification, tick, closed-bar, positions, orders/deals history snapshots.
- Define source-clock admission; preserve raw times and reject unverified/naive timestamps.
- Add heartbeat, freshness, reconnect/backoff, service restart behavior, structured health state.
- Agent initiates outbound authenticated connection only.
- Keep all order functions unavailable/disabled.

Exit gate:
- Actual user's Exness Demo terminal is connected and verified, with credentials entered only into MT5 locally.
- Snapshot values reconcile with MT5 UI for account, symbols, prices, positions, and history.
- Clock/timezone and availability semantics have documented evidence.
- Disconnect, stale data, terminal restart, agent restart, and reconnect tests pass.
- Static/code audit proves no order-send/modify/close path is called or exposed.
- No public MT5 ports.

### Phase 3 — Remote API, durable platform database, and agent channel
Scope:
- Harden existing health API and contract package.
- Add authenticated user endpoints and separate agent-device authentication.
- Add device enrollment, short-lived credentials, rotation/revocation, signed or mutually authenticated agent channel.
- Add durable server database and migrations, event ingestion, deduplication, health state, and audit trail.
- Add secure WebSocket or equivalent push channel.
- Add monitoring, rate limits, backups, retention, and operational health.

Exit gate:
- Only authenticated/authorized user and enrolled agent can access their permitted resources.
- Revoked agent cannot reconnect.
- Replay, duplicate, malformed, stale, and unauthorized messages are rejected safely.
- Database backup/restore and migration tests pass.
- Agent-to-cloud E2E test passes over TLS.
- No broker order endpoints exist in this phase.

### Phase 4 — Responsive read-only dashboard and alerts
Scope:
- Build responsive PWA for desktop and mobile.
- Show connection/service health, account snapshot, market watch, data freshness, positions/history, event timeline, audit records, and alert center.
- Display clear Demo/Live environment labels; no ambiguous state.
- Add alert rules for disconnection, stale data, unexpected position, service failure, and risk/decision blocks.
- Add user preferences and acknowledgement flow.

Exit gate:
- User can sign in and use dashboard from PC and mobile outside the VPS network.
- Displayed values match API/MT5 source snapshots and show their update times.
- Permission checks are tested for every page/action/API.
- Alert delivery, deduplication, retry, acknowledgement, and outage behavior pass.
- No trading action controls are present yet.

### Phase 5 — Real-data Decision Brain signal-only integration
Scope:
- Recover and pin the canonical Decision Brain, Murphy/Nison allowlists, latest TIZ authority, Similarity boundaries, and canonical Risk Engine.
- Resolve exact six-timeframe MTF producer/formula and source clock semantics; do not synthesize missing fields.
- Build only narrow versioned adapters between verified MT5 snapshots and existing project contracts.
- Complete the approved Source → MTF → Murphy → Nison → Memory/Evidence → Knowledge/Decision Handoff → unchanged Decision Brain → Risk flow.
- Persist full evidence lineage and expose explanations/NO_TRADE reasons to dashboard.
- Signal-only: absolutely no broker orders.

Exit gate:
- A real Demo market event completes the single-event E2E with source lineage and verified timestamps.
- Every Brain input is sourced, valid, and as-of safe; unresolved fields cause abstention.
- Canonical 3R Risk Engine is used unchanged and regression tests pass.
- Decision results reconcile with the existing Brain contract.
- Restart/replay/deduplication and no-lookahead tests pass.
- Gate 3C and any newer authoritative gates are PASS on exact commit/artifacts.
- No order-send path.

### Phase 6 — Governed learning and improvement reports
Scope:
- Integrate learning contracts and append-only store after source compatibility audit.
- Record decisions, evidence IDs, model/rule/risk versions, NO_TRADE observations, and outcomes only after their outcome windows mature.
- Distinguish forward/Demo observation from training eligibility.
- Use only the official governed 2016–2024 runner and manifest for candidate evaluation.
- Report performance by symbol, timeframe, market condition, rule family, and decision state only where sample size supports it.
- Compare Champion vs Challenger; include uncertainty, sample size, costs, drawdown, and failure cases.
- Manual-only promotion, version pinning, rollback, and audit trail.

Exit gate:
- Persistence, immutability, idempotency, maturity, chronology, and leakage tests pass.
- 2025 is excluded and demonstrably untouched.
- Official governed evaluation manifest passes before any candidate is eligible.
- Reports are reproducible from immutable data/code/version manifests.
- Candidate never self-promotes or changes rules/risk/execution permissions.
- User can inspect why a candidate is better/worse and approve/reject it explicitly.

### Phase 7 — Demo execution adapter and lifecycle
Scope:
- Only after Phase 5 and required risk/clock/data gates pass.
- Implement broker-specific volume/lot sizing using MT5 account/symbol properties and MT5 profit/margin calculations.
- Define OrderIntent, BrokerOrderReceipt, idempotency, expiry, and correlation contracts.
- Implement Demo-only allowlist and hard environment guard.
- Implement submit/modify/cancel/close lifecycle, partial fills, rejections, requotes, market-closed, margin errors, and reconciliation.
- Separate emergency stop from close-all.
- Add kill switch, rate/size limits, and operator confirmation controls.

Exit gate:
- Independent review of execution code and threat model.
- Actual Demo order lifecycle passes all normal and failure scenarios.
- Duplicate/replayed requests cannot create duplicate orders.
- Restart/reconnect reconciles broker state before any retry.
- Risk is recalculated after broker lot-step rounding and meets canonical constraints.
- Emergency stop blocks new entries; close-all requires separate explicit confirmation.
- All actions have immutable audit records.
- Live trading remains disabled.

### Phase 8 — Production hardening and live-readiness decision
Scope:
- Operational SLOs, logs/metrics/traces, alert routing, backup/restore, disaster recovery, patching, secrets rotation, access review, incident runbooks.
- Security penetration review and failure injection.
- Release packaging, deployment automation, rollback, and version pinning.
- Review Demo evidence, risk limits, broker behavior, and operational supervision requirements.
- Prepare a separate live-readiness decision pack.

Exit gate:
- Security and operations reviews pass with no critical/high unresolved issues.
- Backup/restore, failover/restart, incident response, and rollback are exercised.
- All previous phases remain PASS on the release candidate.
- A separate explicit user approval for Live is recorded. Without it, system remains Demo-only.

---

## 6. Active phase board

Only one phase may be active.

| Phase | Name | Status | Evidence / blocker |
|---|---|---|---|
| 0 | Baseline recovery and dependency lock | BLOCKED / IN_PROGRESS | See `PROJECT_INDEX/REMOTE_MT5_PHASE_0_COMPATIBILITY_REVIEW_2026-12-04.md`; Phase 1 remains locked until all blockers close |
| 1 | Security design and authentication | NOT_STARTED | Must wait for Phase 0 PASS |
| 2 | Read-only MT5 Demo Agent | NOT_STARTED | Must wait for Phase 1 PASS |
| 3 | API, database, agent channel | NOT_STARTED | Must wait for Phase 2 PASS |
| 4 | Read-only dashboard and alerts | NOT_STARTED | Must wait for Phase 3 PASS |
| 5 | Decision Brain signal-only integration | NOT_STARTED | Must wait for Phase 4 PASS and MTF/clock source closure |
| 6 | Governed learning reports | NOT_STARTED | Must wait for Phase 5 PASS |
| 7 | Demo execution adapter | NOT_STARTED | Must wait for Phase 5 PASS and all execution prerequisites |
| 8 | Production hardening / live-readiness | NOT_STARTED | Must wait for all prior gates |

**Current active phase: Phase 0 only.** No parallel implementation of later phases.

## 7. Standard phase completion report

Every phase must finish with this exact report:

- Phase ID / name:
- Status: PASS / BLOCKED / IN_PROGRESS
- Branch and exact commit SHA:
- Compatibility audit:
- Files/components changed:
- Tests run (exact commands/workflow IDs):
- Runtime environment tested:
- Evidence/artifact links:
- Acceptance checklist: each item PASS/FAIL/NOT_RUN
- Protected boundaries rechecked:
- Known residual risks:
- Rollback method:
- Next phase authorization: READY / NOT_READY

If any mandatory acceptance item is FAIL or NOT_RUN, the phase is not complete.

## 8. Change control and anti-drift rules

- This roadmap is updated in the same PR or a dedicated documentation PR whenever phase status, architecture, dependency, or acceptance criteria materially change.
- Keep one active implementation PR/branch for the active phase unless a narrowly justified test/docs companion is required.
- Do not start dashboard design, execution, or model tuning while earlier phase gates are open.
- Do not merge stacked PRs out of dependency order.
- No branch may target `main` for experimental work.
- No PR is merged automatically. Review and merge authorization remain separate.
- Every code change needs a compatibility audit, tests, and rollback note.
- When an issue appears, fix it in the active phase; do not abandon the phase or create a parallel replacement without evidence.
- User-facing progress must distinguish: planned, coded, CI-tested, locally tested, Demo-verified, deployed, and accepted.

## 9. Current known baseline (2026-12-04)

The following is the recorded status from the current project handoff and must be reverified at Phase 0:
- PR #149: master brief and initial compatibility audit, documentation-only, draft/unmerged.
- PR #150: versioned remote platform contracts V1; schema tests reported PASS; draft/unmerged.
- PR #151: minimal read-only health API V1; API tests reported PASS; draft/unmerged and stacked on #150.
- PR #152: governed learning/improvement contracts and policy; tests reported PASS; draft/unmerged and stacked on #151/#150.
- PR #153: append-only SQLite learning observation store; tests reported PASS; draft/unmerged and stacked on #152/#151/#150.
- No secure authentication, deployed dashboard, verified MT5 connection, remote agent channel, live data E2E, or broker execution is claimed by this roadmap.
- Reported CI passes are unit/API/schema evidence only, not deployment, model training, backtest, MT5, or broker verification.

## 10. Immediate next task — Phase 0 only

1. Recover the newest authoritative Master KB / governance handoff and protected-file list.
2. Resolve the exact PR #150–#153 chain, including base synchronization and fresh CI on each latest merge ref.
3. Close the recursive secret-metadata and 2025 timestamp/split boundary findings with green CI evidence.
4. Resolve the official development runner's 2025 source-ingestion boundary; no 2025 tuning or development selection.
5. Complete the evidence-backed Phase 0 closeout report.
6. Mark Phase 0 PASS only when every blocker and exit criterion is satisfied. Until then, do not implement authentication or later phases.

**Reminder:** The user wants steady completion without wandering. Be persistent on errors, but never bypass a gate to appear fast.
