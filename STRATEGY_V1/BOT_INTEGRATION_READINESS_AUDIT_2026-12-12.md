# Bot / Decision Brain / MT5 Integration Readiness Audit
Date: 2026-12-12
Scope: read-only inspection of existing repository files; no production code modified.
Branch under review: bot/decision-brain-offline-event-runner-v1
Strategy branch: strategy/adaptive-multi-evidence-v1-audit

## Executive result

The existing offline Decision Brain runner is not yet a live MT5 bot. It is an orchestration layer that accepts a prebuilt source-backed event envelope and calls the existing Gate 3C runtime. It does not generate market evidence, indicators, Murphy/Nison evidence, MTF values, historical matches, or risk inputs.

The current Gate 3C implementation explicitly sets DYNAMIC_MTF_RUNTIME_AUTHORIZED = False. A valid event is therefore blocked at the Dynamic MTF authorization gate before the full Decision Brain bridge can produce an executable result. This is an intentional governance boundary, not a defect to bypass.

## Existing MT5 display bridge found on main

Files inspected:
- MT5/Decision_Brain_V1.mq5
- tools/mt5_decision_brain_bridge.py
- RECOVERED_SOURCES/DECISION_BRAIN_V1/decision_brain.py
- MT5/README.md

Findings:
1. The Python HTTP service binds to 127.0.0.1:8765 and exposes /health and /assess.
2. The service calls the recovered Brain V1 assess(row, similarity=None) function. That function is an evidence aggregator / market-state assessor, not the governed Murphy + Nison + Risk decision pipeline.
3. The MQL5 indicator sends six timeframe regime values, mtf_trend_score, and volume_available=false. It does not send the full OHLC/market event, source provenance, Murphy rule rows, Nison 44-rule envelope, canonical risk evidence, or execution plan inputs.
4. The indicator calculates EMA50/EMA200 regime values in MQL5. These are display adapter features, not source-backed governed evidence from the existing market-state producer.
5. Static source review found the displayed MQL5 file appears to omit the closing brace for RequestBrain() before OnInit(). This is a likely compile blocker and must be verified/fixed in MetaEditor before claiming the indicator runs. No MetaEditor compilation was performed in this audit.
6. The README explicitly describes this as a display/analysis indicator with order execution disabled.

## Existing governed runner on the bot branch

Files inspected:
- RUNTIME/DECISION_RUNTIME_V1/offline_event_runner_v1.py
- RUNTIME/DECISION_RUNTIME_V1/gate3c_single_event_e2e_v1.py
- RUNTIME/DECISION_RUNTIME_V1/full_brain_runtime_bridge_v1.py
- RUNTIME/DECISION_RUNTIME_V1/mtf_brain_input_join_v1.py
- RUNTIME/DECISION_RUNTIME_V1/market_state_fixture_diagnostic_v1.py

Findings:
1. offline_event_runner_v1.py accepts prebuilt JSON/JSONL events and passes each event unchanged to Gate 3C. It rejects timestamps outside 2016-2024, including all 2025 dates.
2. Gate 3C requires source-backed MTF fields in both the MTF and brain_row groups.
3. Gate 3C currently blocks at Dynamic MTF because DYNAMIC_MTF_RUNTIME_AUTHORIZED is False.
4. The existing full-brain bridge preserves Murphy as primary directional context, Nison as confirmation, TIZ as metadata-only, Similarity as historical evidence, and canonical Risk as a hard gate.
5. The existing MTF join is a point-in-time backward as-of join and fails closed on missing or future data.
6. The current fixture diagnostic deliberately supplies no MTF, Murphy, Nison, or Risk evidence and labels those events NOT_EVALUABLE. It is not a live data producer.

## Integration decision

Do not connect the current display-only MT5 indicator directly to the governed Gate 3C runtime and do not flip the Dynamic MTF authorization flag merely to make it pass.

The next implementation must be a separate read-only market-event adapter, with a frozen schema and tests, that:
- emits symbol, source identity, closed-bar timestamps, and OHLC per timeframe;
- rejects incomplete, duplicate, future-dated, or still-open bars;
- computes descriptive features only from closed source bars;
- does not fabricate Murphy/Nison evidence or risk inputs;
- accepts Murphy/Nison only from existing authoritative producers;
- obtains canonical Risk output from the existing Risk Engine (3R minimum);
- invokes the existing Gate 3C unchanged;
- returns NO_TRADE/BLOCKED whenever any required authoritative group is absent;
- has no order-send code and is first observed on MT5 Demo in read-only mode.

## Safety invariants

- 2025 remains locked OOS and is rejected before processing.
- No 2025/2026 market payload is admitted to development research.
- No existing Decision Brain, Murphy, Nison, TIZ, Similarity, MTF, Risk, execution, or market-data producer was modified.
- Canonical runtime minimum RR remains 3.0; frozen candidate-evaluation 2R remains a separate contract.
- No live trading, order submission, or profitability claim is authorized by this audit.

## Verification performed

- Existing isolated Strategy V1 contract workflow: SUCCESS, 20 tests passed.
- Existing offline Decision Brain runner workflow: SUCCESS.
- Source inspection only for the MT5 display bridge; no MT5 terminal, MetaEditor compiler, broker feed, or Demo account session was available to prove live connectivity.
