from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from remote_platform.contracts_v1 import DecisionStatus, Direction
from remote_platform.learning_governance_v1 import (
    CandidateExperiment, DatasetUse, GateStatus, LearningDatasetManifest,
    LearningObservation, ObservationKind, OutcomeLabel, PromotionStatus,
    assess_candidate_learning_eligibility,
)


UTC = timezone.utc
NOW = datetime(2024, 12, 31, 20, 0, tzinfo=UTC)
HASH = "a" * 64


def trade_observation(**overrides):
    data = dict(
        observation_id=uuid4(), decision_id=uuid4(), kind=ObservationKind.TRADE,
        symbol="eurusd", direction=Direction.BUY,
        decision_status=DecisionStatus.SIGNAL_READY, decision_at_utc=NOW,
        features_as_of_utc=NOW - timedelta(minutes=1),
        outcome_window_start_utc=NOW,
        outcome_window_end_utc=NOW + timedelta(hours=4),
        label_available_at_utc=NOW + timedelta(hours=4),
        outcome_label=OutcomeLabel.WIN, realized_r=Decimal("1.8"),
        source_manifest_sha256=HASH, feature_contract_version="features-v1",
        brain_version="brain-v1", risk_contract_version="risk-v1",
        dataset_use=DatasetUse.TRAINING,
    )
    data.update(overrides)
    return data


def manifest(**overrides):
    data = dict(
        dataset_id=uuid4(), dataset_use=DatasetUse.TRAINING,
        start_at_utc=datetime(2016, 1, 1, tzinfo=UTC),
        end_at_utc=datetime(2024, 12, 31, 23, 59, tzinfo=UTC),
        training_start_at_utc=datetime(2016, 1, 1, tzinfo=UTC),
        training_end_at_utc=datetime(2022, 12, 31, 23, 59, tzinfo=UTC),
        validation_start_at_utc=datetime(2023, 1, 1, tzinfo=UTC),
        validation_end_at_utc=datetime(2024, 12, 31, 23, 59, tzinfo=UTC),
        included_years=tuple(range(2016, 2025)), excluded_years=(2025,),
        row_count=100, source_manifest_sha256=HASH, data_sha256="b" * 64,
        official_runner_path="BACKTEST/DEV_BACKTEST_RUNNER_V1.py",
        official_run_id="not-run-yet", validation_manifest_sha256="c" * 64,
        official_validation_status="NOT_RUN",
    )
    data.update(overrides)
    return data


def test_learning_observation_accepts_point_in_time_record_and_future_label():
    result = LearningObservation(**trade_observation())
    assert result.symbol == "EURUSD"
    assert result.label_available_at_utc >= result.outcome_window_end_utc


def test_learning_observation_rejects_future_features():
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(features_as_of_utc=NOW + timedelta(seconds=1)))


def test_learning_observation_rejects_label_before_outcome_window_closes():
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(label_available_at_utc=NOW + timedelta(hours=3)))


def test_learning_observation_rejects_2025_training_and_validation():
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=datetime(2025, 3, 1, tzinfo=UTC),
            features_as_of_utc=datetime(2025, 3, 1, tzinfo=UTC),
        ))
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=datetime(2025, 3, 1, tzinfo=UTC),
            features_as_of_utc=datetime(2025, 3, 1, tzinfo=UTC),
            dataset_use=DatasetUse.VALIDATION,
        ))


def test_no_trade_is_recorded_without_fabricated_outcome():
    result = LearningObservation(
        observation_id=uuid4(), decision_id=uuid4(), kind=ObservationKind.NO_TRADE,
        symbol="EURUSD", direction=Direction.NO_TRADE,
        decision_status=DecisionStatus.NO_TRADE, decision_at_utc=NOW,
        features_as_of_utc=NOW, source_manifest_sha256=HASH,
        feature_contract_version="features-v1", brain_version="brain-v1",
        risk_contract_version="risk-v1", dataset_use=DatasetUse.TRAINING,
    )
    assert result.outcome_label is None


def test_dataset_manifest_rejects_2025_and_non_chronological_splits():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(included_years=tuple(range(2016, 2026))))
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(
            validation_start_at_utc=datetime(2022, 1, 1, tzinfo=UTC)
        ))


def test_learning_gate_blocks_until_official_governed_validation_passes():
    pending = LearningDatasetManifest(**manifest())
    result = assess_candidate_learning_eligibility(pending, checked_at_utc=NOW)
    assert result.status == GateStatus.BLOCKED
    assert "OFFICIAL_2016_2024_VALIDATION_NOT_PASS" in result.reasons
    assert result.automatic_training_enabled is False
    assert result.automatic_promotion_enabled is False


def test_learning_gate_allows_offline_candidate_evaluation_only_after_official_pass():
    approved_manifest = LearningDatasetManifest(**manifest(official_validation_status="PASS"))
    result = assess_candidate_learning_eligibility(approved_manifest, checked_at_utc=NOW)
    assert result.status == GateStatus.ELIGIBLE_FOR_OFFLINE_CANDIDATE_EVALUATION
    assert result.automatic_training_enabled is False
    assert result.automatic_promotion_enabled is False


def test_candidate_experiment_requires_official_validation_pass_and_manual_approval():
    base = dict(
        experiment_id=uuid4(), baseline_version="champion-v1",
        challenger_version="challenger-v2", dataset_manifest_id=uuid4(),
        dataset_manifest_sha256=HASH, official_validation_status="PASS",
        evaluation_artifact_sha256="d" * 64,
        metrics={"net_r": Decimal("12.4"), "max_drawdown": Decimal("4.1")},
    )
    result = CandidateExperiment(**base)
    assert result.promotion_status == PromotionStatus.NOT_PROPOSED
    with pytest.raises(ValidationError):
        CandidateExperiment(**{**base, "official_validation_status": "NOT_RUN"})
    with pytest.raises(ValidationError):
        CandidateExperiment(**{
            **base, "promotion_status": PromotionStatus.APPROVED_MANUALLY
        })
    manually_approved = CandidateExperiment(**{
        **base, "promotion_status": PromotionStatus.APPROVED_MANUALLY,
        "manual_approver": "project-owner", "manual_approval_reference": "approval-record-001",
    })
    assert manually_approved.promotion_status == PromotionStatus.APPROVED_MANUALLY


def test_learning_gate_forbids_automatic_training_and_promotion():
    from remote_platform.learning_governance_v1 import LearningGateResult

    with pytest.raises(ValidationError):
        LearningGateResult(
            status=GateStatus.BLOCKED, reasons=("validation pending",),
            automatic_training_enabled=True, checked_at_utc=NOW,
        )


def test_dataset_manifest_rejects_date_range_crossing_into_2025():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(
            end_at_utc=datetime(2025, 1, 1, tzinfo=UTC)
        ))


def test_2026_demo_observation_can_be_recorded_but_not_used_for_training():
    demo_time = datetime(2026, 6, 1, tzinfo=UTC)
    observed = LearningObservation(**trade_observation(
        decision_at_utc=demo_time,
        features_as_of_utc=demo_time - timedelta(minutes=1),
        outcome_window_start_utc=demo_time,
        outcome_window_end_utc=demo_time + timedelta(hours=1),
        label_available_at_utc=demo_time + timedelta(hours=1),
        dataset_use=DatasetUse.OBSERVATION_ONLY,
    ))
    assert observed.dataset_use == DatasetUse.OBSERVATION_ONLY
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=demo_time,
            features_as_of_utc=demo_time - timedelta(minutes=1),
            outcome_window_start_utc=demo_time,
            outcome_window_end_utc=demo_time + timedelta(hours=1),
            label_available_at_utc=demo_time + timedelta(hours=1),
            dataset_use=DatasetUse.TRAINING,
        ))


def test_2025_oos_is_rejected_even_for_observation_only():
    oos_time = datetime(2025, 6, 1, tzinfo=UTC)
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=oos_time,
            features_as_of_utc=oos_time - timedelta(minutes=1),
            outcome_window_start_utc=oos_time,
            outcome_window_end_utc=oos_time + timedelta(hours=1),
            label_available_at_utc=oos_time + timedelta(hours=1),
            dataset_use=DatasetUse.OBSERVATION_ONLY,
        ))


def test_observation_dataset_manifest_cannot_cross_2025():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(
            dataset_use=DatasetUse.OBSERVATION_ONLY,
            start_at_utc=datetime(2024, 12, 1, tzinfo=UTC),
            end_at_utc=datetime(2026, 1, 1, tzinfo=UTC),
            training_start_at_utc=None, training_end_at_utc=None,
            validation_start_at_utc=None, validation_end_at_utc=None,
        ))


def test_2025_is_rejected_in_any_learning_observation_timestamp():
    demo_time = datetime(2026, 6, 1, tzinfo=UTC)
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=demo_time,
            features_as_of_utc=datetime(2025, 12, 31, 23, 59, tzinfo=UTC),
            outcome_window_start_utc=demo_time,
            outcome_window_end_utc=demo_time + timedelta(hours=1),
            label_available_at_utc=demo_time + timedelta(hours=1),
            dataset_use=DatasetUse.OBSERVATION_ONLY,
        ))


def test_development_outcome_window_cannot_cross_into_2025():
    decision = datetime(2024, 12, 31, 23, 0, tzinfo=UTC)
    with pytest.raises(ValidationError):
        LearningObservation(**trade_observation(
            decision_at_utc=decision,
            features_as_of_utc=decision - timedelta(minutes=1),
            outcome_window_start_utc=decision,
            outcome_window_end_utc=datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
            label_available_at_utc=datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
        ))


def test_learning_manifest_rejects_2025_in_validation_split():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(
            validation_end_at_utc=datetime(2025, 1, 1, tzinfo=UTC),
        ))


def test_learning_manifest_requires_splits_inside_dataset_range():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(
            training_start_at_utc=datetime(2015, 12, 31, tzinfo=UTC),
        ))


def test_learning_manifest_rejects_out_of_scope_included_years():
    with pytest.raises(ValidationError):
        LearningDatasetManifest(**manifest(included_years=(2016, 2024, 2026)))
