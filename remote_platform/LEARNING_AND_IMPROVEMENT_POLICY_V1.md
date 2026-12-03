# Learning & Improvement Policy V1

**Status:** Governed capability foundation — no autonomous model updates.

## Purpose

The bot should become better at evaluating its own decisions over time. Improvement must be evidence-led, reproducible, and reversible. The system therefore separates:

1. **Observation:** record every decision, including NO_TRADE, with exact point-in-time evidence and component versions.
2. **Outcome labeling:** attach a trade outcome only after its declared outcome window closes. Keep realized outcome, costs, and provenance tied to the original decision.
3. **Durable feedback storage:** append validated observations to an immutable, idempotent local store. Existing records cannot be edited or deleted through the V1 store.
4. **Offline candidate evaluation:** compare a challenger with the current champion using the existing official 2016–2024 governed runner and its validation artifacts.
5. **Human-controlled promotion:** a challenger remains a candidate until a separate, explicit approval is recorded. No automatic production promotion.

## Non-negotiable protections

- 2025 is locked OOS and is rejected from all learning observations and dataset ranges, including observation-only. No 2025 data may be read, downloaded, filtered, trained on, calibrated, tuned, or used for development.
- The current governed development learning scope is 2016–2024 only.
- The official existing runner remains authoritative. This package does not create a parallel backtest or train a replacement Decision Brain.
- Until the official 2016–2024 validation manifest passes, candidate-learning eligibility is BLOCKED.
- 2026+ Demo/forward observations may be recorded as OBSERVATION_ONLY for monitoring and later governed review, but V1 does not authorize using them for training or tuning.
- Murphy remains the technical/directional evidence layer; Nison remains confirmation/contradiction only; TIZ is optional audit metadata only under the 2026-11-12 authority decision and cannot block, allow, or alter a decision; Similarity remains historical evidence only; canonical Risk remains a hard gate.
- Learning cannot change frozen book-rule semantics, the canonical 3R risk minimum, risk limits, broker sizing, or execution permissions.
- Learning cannot create a direction from NO_TRADE or override a hard gate.
- Automatic training and automatic promotion are disabled.

## Required learning record

Each observation records:
- decision ID and timestamp;
- feature/evidence as-of timestamp;
- source manifest hash;
- Brain, feature contract, and risk contract versions;
- decision status and direction;
- outcome window and label-availability timestamp;
- outcome label and realized R only after the label is mature;
- whether the record is training, validation, or observation-only.

The learning pipeline must reject future features, premature outcome labels, and all 2025 records.

## Candidate review and rollback

A candidate evaluation must preserve:
- champion and challenger version IDs;
- immutable dataset and validation-manifest hashes;
- official runner path and run ID;
- measured metrics and raw evaluation artifact hash;
- manual approval identity/reference if promotion is ever approved.

Promotion requires explicit manual approval. Rollback must restore the previous champion version without changing historical observation records. Every promotion/rollback must create an immutable audit event.

## V1 implementation boundary

This release adds schemas, eligibility gates, an append-only local observation store, and tests. It does not:
- train an ML model;
- tune thresholds or rules;
- read 2025 data;
- run a backtest;
- alter Decision Brain or Risk Engine;
- connect to MT5;
- expose a public feedback API;
- place, modify, or close trades.

A green unit-test workflow proves contract/store behavior only. It does not prove model quality, profitability, or production readiness.
