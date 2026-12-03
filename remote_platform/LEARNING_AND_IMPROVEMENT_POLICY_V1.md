# Learning & Improvement Policy V1

**Status:** Governed capability foundation — no autonomous model updates.

## Purpose

The bot should become better at evaluating its own decisions over time. Improvement must be evidence-led, reproducible, and reversible. The system therefore separates:

1. **Observation:** record every decision, including NO_TRADE, with exact point-in-time evidence and component versions.
2. **Outcome labeling:** attach a trade outcome only after its declared outcome window closes. Keep realized outcome, costs, and provenance tied to the original decision.
3. **Offline candidate evaluation:** compare a challenger with the current champion using the existing official 2016–2024 governed runner and its validation artifacts.
4. **Human-controlled promotion:** a challenger remains a candidate until a separate, explicit approval is recorded. No automatic production promotion.

## Non-negotiable protections

- 2025 is locked OOS and must never be used for training, calibration, parameter selection, feature selection, threshold selection, or implementation selection.
- The current governed development learning scope is 2016–2024 only.
- The official existing runner remains authoritative. This package does not create a parallel backtest or train a replacement Decision Brain.
- Until the official 2016–2024 validation manifest passes, candidate-learning eligibility is BLOCKED.
- New Demo/live observations may be recorded for monitoring and later review, but this V1 contract does not authorize using them for training or tuning.
- Murphy remains the technical/directional evidence layer; Nison remains confirmation/contradiction only; TIZ is optional audit metadata only under the 2026-11-12 authority decision and cannot block, allow, or alter a decision; Similarity remains historical evidence only; canonical Risk remains a hard gate.
- Learning cannot change frozen book-rule semantics, the canonical 3R risk minimum, risk limits, broker sizing, or execution permissions.
- Learning cannot create a direction from NO_TRADE or override a hard gate.
- Automatic training and automatic promotion are disabled.

## What can improve

After governance gates pass, a future offline candidate workflow may evaluate approved feature/evidence representations, ranking/calibration metadata, or decision-quality analysis without changing the source rule semantics. Any change to rule logic, risk, feature definitions, thresholds, or execution behavior requires its own compatibility audit, versioned proposal, tests, and explicit approval.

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

The learning pipeline must reject future features, premature outcome labels, and 2025 training/validation records.

## Candidate review and rollback

A candidate evaluation must preserve:
- champion and challenger version IDs;
- immutable dataset and validation-manifest hashes;
- official runner path and run ID;
- measured metrics and raw evaluation artifact hash;
- manual approval identity/reference if promotion is ever approved.

Promotion requires explicit manual approval. Rollback must restore the previous champion version without changing historical observation records. Every promotion/rollback must create an immutable audit event.

## V1 implementation boundary

This release adds schemas, eligibility gates, and tests only. It does not:
- train an ML model;
- tune thresholds or rules;
- read 2025 data;
- run a backtest;
- alter Decision Brain or Risk Engine;
- connect to MT5;
- place, modify, or close trades.

A green unit-test workflow proves contract behavior only. It does not prove model quality, profitability, or production readiness.
